"""Synthetic tests of the parent codec. Never imports a panel or loads a draw."""
import sys
from pathlib import Path
from itertools import product
from math import comb
from struct import pack
import json

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "study")]
from verify import verify, verify_rom, _HEADS
import codec, digits, mix, device, arc_math


def need(x, msg):
    if not x:
        raise ArithmeticError(msg)


def reject(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise ArithmeticError("accepted incorrect binding")


def replace(buf, offset, width, value):
    need(0 <= value < 1 << width, "test field out of range")
    shift = len(buf)*8 - offset - width
    mask = ((1 << width) - 1) << shift
    return ((int.from_bytes(buf, "big") & ~mask) | (value << shift)).to_bytes(len(buf), "big")


def run(n, key, u):
    return pack("<5h", key, *u) * n


def bins(n, key, u):
    return [(key, (n, *(a*n for a in u)))] if n else []


def check_symbols(fetch):
    lengths = []
    for n in range(2049):
        width = (256*n).bit_length()
        length = 12 if not n else (246+5*n)//6 if n <= 40 else 19+4*width
        need(length <= min(99, 41 + 5*n//6), "length bound")
        lengths.append(length)
        for signs in product((-128, 128), repeat=4):
            coords = tuple(a*n for a in signs)
            token, bits = codec.emit(n, coords)
            need(bits == length and 0 <= token < 1 << bits, "symbol range")
            if not n:
                need(token == 16, "empty symbol")
                continue
            if n > 40:
                need(token >> (4*width) == n-41, "escape count")
            got = next(digits.unpack3(lambda _: token << (128-bits), fetch))
            need(got == (-128, (n, *coords)), "corner decode")
        for sign in (-1, 1):
            v = [0, 0, 0, sign * (128*n+1)]
            try:
                codec.emit(n, v)
            except (ValueError, AssertionError, ArithmeticError, RuntimeError):
                continue
            raise ArithmeticError("accepted out-of-range sum")
    tested = 0
    for head in range(17, len(_HEADS)):
        n, suffix, base, limit = _HEADS[head]
        hi = min(limit, base+(1 << suffix))-1
        for rank in (base, (base+hi)//2, hi):
            word = ((head << suffix)+(rank-base)) << (116-suffix)
            k, entry = next(digits.unpack3(lambda _: word, fetch))
            digits0 = [(rank//((256*n+1)**j)) % (256*n+1) - 128*n for j in (3,2,1,0)]
            need(k == -128 and entry == (n, *digits0), "suffix or digit boundary")
            tested += 1
    need(len(_HEADS) == 4090, "reserved heads")
    return lengths, tested


def check_packets(fetch):
    u = (-128, 0, 1, 128)
    v = (127, -128, 0, -1)
    for n in range(2049):
        raw = run(n,-128,u) + run(2048-n,128,v)
        expected = bins(n,-128,u) + bins(2048-n,128,v)
        blob = codec.histogram(expected)
        need(verify(raw, blob), "raw check")
        got = list(digits.unpack3(codec.stream(blob),fetch))
        need(got == expected, "packed stream check")
    # A count-one symbol has length 41, stepping through every bit alignment.
    for i in range(8):
        expected = sum((bins(1,k,u) for k in range(i)), []) + bins(2048-i,128,v)
        blob = codec.histogram(expected)
        need(list(digits.unpack3(codec.stream(blob),fetch)) == expected, "escape alignment")
    for mask in range(16):
        u = tuple(128 if mask & (1 << j) else 0 for j in range(4))
        raw = run(2048, -128, u)
        blob = codec.build3(raw)[:1536]
        need(blob[0] == mask and verify(raw, blob), "activity")
    return 2049


def check_rom(section):
    need(verify_rom(section), "ROM section")
    for pos in (0,60,64,68,4090*4-1,4090*4,16383,16384,16743):
        bad = bytearray(section)
        bad[pos] ^= 1
        reject(verify_rom, bytes(bad))
    for n in range(40):
        pos = 16384 + 9*n
        bad = bytearray(section)
        bad[pos:pos+9] = bytes(9)
        reject(verify_rom, bytes(bad))
    reject(verify_rom,section[:-1])
    reject(verify_rom,section+b"x")


def check_corruption(raw, blob):
    cases = [blob[:-1], blob+b"x", b"", replace(blob,0,8,255), replace(blob,0,8,0),
             replace(blob,8,19,2047), replace(blob,8,19,2007),
             replace(blob,8,39,1_000_000), replace(blob,8,12,16)]
    for head in range(4090,4096):
        cases.append(replace(blob,8,12,head))
    for bit in range(len(blob)*8-37, len(blob)*8):
        cases.append(replace(blob,bit,1,1))
    for head in range(17, len(_HEADS)):
        _, suffix, base, bound = _HEADS[head]
        if base + (1 << suffix) > bound:
            cases.append(replace(blob,8,12+suffix,(head << suffix) + bound-base))
    for bad in cases:
        reject(verify,raw,bad)
    for i in range(5):
        for value in (-129,129):
            wrong = bytearray(raw)
            wrong[i*2:i*2+2] = pack("<h",value)
            reject(verify,bytes(wrong),blob)
    reject(verify,raw[10:],blob)
    reject(verify,raw+bytes(10),blob)
    reject(verify,bytes(20480),blob)
    # Legal escape count, illegal endpoint digit above 256*n.
    u = (128, 0, 0, 0)
    raw2 = run(2048, -128, u)
    b2 = codec.build3(raw2)[:1536]
    reject(verify,raw2,replace(b2,8+19,20,524289))
    return len(cases)+14


def fixture(starts, p):
    terms = {}
    for base in starts:
        for j in range(p+1):
            terms[base+j] = (-1)**(p-j) * comb(p,j)
    mass = {k: max(1,(abs(terms.get(k,0))+127)//128) for k in range(-128,129)}
    # Spread spare rows over keys, keeping all counts in the small bucket.
    for i in range(2048-sum(mass.values())):
        mass[(i%257)-128] += 1
    raw = bytearray()
    for k,n in mass.items():
        s = terms.get(k,0)
        a, r = divmod(s,n)
        for j in range(n):
            v = a + (j < r)
            raw += run(1,k,(v,v,-v,-v))
    need(max(mass.values())<=40 and len(raw)==20480, "fixture")
    return bytes(raw)


def check_range(tab):
    # Bound every common exponential center and projection center directly.
    from rom import common_read
    S = 1 << 344
    buf = tab["Mix"]
    need(buf[:5676] == tab["Pack3"][:5676], "common weights")
    for t in range(-2048,2049):
        a = common_read(buf,"high",t//64)
        b = common_read(buf,"low",t%64)
        h = (a*b)//S + 29
        need((a*b).bit_length()>511 and h*56 > S and h < 56*S, "high range")
    sizes = tuple(map(sum,arc_math.sizes(13)))
    need(sizes == (86,97,97,97,97), "projection field widths")
    for q in mix.TICKS:
        coef, unit = arc_math.getpoly(buf,q,13)
        need(0 < unit * (1<<32) < S//4, "radius range")
        for k in range(-128,129):
            h = 0
            for j,c in enumerate(coef):
                t = k + (j-1)//2
                v = comb(t,j) if t>=0 else (-1)**j * comb(j-t-1,j)
                h += c*v
            need(h*56 > S and h < 56*S, "projected center range")


def check_readers(tab, tight, sparse):
    names = ("Pack3","Mix","MixU","MixG","MixL")
    rows = [("tight",tight),("strong",fixture([-128,-64,0],14)),
            ("join",fixture(range(-128,-95,3),2)),("empty",bytes(20480)),("list",sparse)]
    runs = []
    for kind, raw in rows:
        for name in names:
            sealed = device.build(name,raw,6,tab[name])
            off = 0 if name == "Pack3" else 512
            blob = sealed[off:off+1536]
            need(verify(raw,blob) and not any(sealed[off+1536:]), "sealed histogram")
            if name != "Pack3":
                bykey = {}
                from struct import iter_unpack
                for k,*vals in iter_unpack("<5h",raw):
                    bykey.setdefault(k,[0]*4)
                    for axis,value in enumerate(vals):
                        bykey[k][axis] += value
                direct = [29*2048]+[29*sum(map(abs,col)) for col in zip(*bykey.values())]
                encoded = [int.from_bytes(sealed[j:j+3],"little") for j in range(2,17,3)]
                need(direct==encoded,"stored fallback radii")
                mode = {"strong":2,"join":3,"empty":0,"list":1}.get(kind)
                need(mode is None or sealed[511] == mode, "mode")
            for q in (-16,1,16):
                result = device.read(name,tab,q,6,sealed)
                stages = [x["action"] for x in result["trace"]]
                need(result["denied"] is None and result["credits"]<=24576, "meter")
                if kind=="strong":
                    need(stages[-1]=="packed" and result["outcome"] ==
                         ("IMPOSSIBLE" if q==1 else "YES"), "fallback decision")
                    if name != "Pack3":
                        need(stages == ["projection","packed"] and
                             result["visits"] == [1,2,3,4], "actual fallback")
                runs.append((name,kind,q,result["credits"],stages))
    return {"queries":len(runs),"max_observed":max(r[3] for r in runs),
            "projection_fallbacks":sum(r[4]==["projection","packed"] for r in runs)}


def check_meter(table, samples):
    records = []
    for raw in samples:
        blob = codec.build3(raw)[:1536]
        groups = device.raw_bins(raw)
        small = sum(1<=v[0]<=40 for _,v in groups)
        large = len(groups)-small
        cost = 1+12*(257-small-large)+50*small+38*large
        m = codec.Meter3(24576,table)
        u = list(m.fn.unpack3(codec.stream(blob),m.grab))
        need(groups == u and m.cost==cost, "metered unpack")
        need(m.traffic == 257*4+small*9, "table traffic")
        m2 = codec.Meter3(24576,table)
        r = m2.fn.charges3(blob[0])
        need(m2.cost==8, "header credits")
        m2.fn.high(m2.grab,m2.fn.unpack3(codec.stream(blob),m2.grab),16,r)
        need(m2.cost==8+cost+35*len(groups)+10, "before gate")
        records.append([small,large,cost,m2.cost])
    return records


def main():
    table = codec.rom3()
    tab = {"Pack3":table, **mix.make(["Mix","MixU","MixG","MixL"])}
    check_rom(table[5676:22420])
    for key in tab:
        if key != "Pack3":
            need(verify_rom(tab[key][30000:46744]),"composite ROM")
    def fetch(kind,index,_):
        if kind == "prefix":
            return int.from_bytes(table[5676+4*index:5680+4*index],"little")
        need(kind == "inverse","lookup")
        return int.from_bytes(table[22060+9*(index-1):22060+9*index],"little")
    lengths, ranks = check_symbols(fetch)
    packets = check_packets(fetch)
    counts = [12]*84+[8]+[6]*172
    tight = b"".join(run(n,k,(-128,-1,128,128)) for k,n in zip(range(-128,129),counts))
    blob = codec.build3(tight)[:1536]
    need(verify(tight,blob) and sum(lengths[n] for n in counts)+8==12251, "attainment")
    sparse = run(2048,-128,(128,-128,1,-1))
    malicious = check_corruption(tight,blob)
    meter = check_meter(table,[tight,sparse,run(41,-1,(1,2,3,4))+run(2007,1,(0,0,0,0)),
                              run(1,-1,(1,2,3,4))+run(2047,1,(1,2,3,4))])
    check_range(tab)
    summary = check_readers(tab,tight,sparse)
    print(json.dumps({"counts":packets,"corners":16*len(lengths),"rank_tests":ranks,
                      "negative_packet_tests":malicious,"meter":meter,"readers":summary},indent=2))


if __name__=="__main__":
    main()
