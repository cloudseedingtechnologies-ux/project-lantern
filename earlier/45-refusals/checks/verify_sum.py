"""Independent A1 proof of the 65,537-token sum_pair, on the registered inputs.
Run with the previous replay's results/cross directory as the sole argument.
Desktop records the first page after the native driver checks every repeated
packet for equality. The proof expands that representation by multiplicities.
"""
import hashlib, json, struct, sys, zlib
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

DIGEST = {
    'original': '85e98a3520ac88ff29f911de2bccbb6238e41a12c43d12dcdf3431d9ebd11765',
    'guard': '90584210c8c4bc409339089af1870622c135b7ca639f61de0ae036bcd37b35ab'}
WIRE = 'f6b361d01a0afe9d4b6f47f136788887dc14bc9810a73033d907a49943bcc69d'
MODES = ['FP64', 'FP32', 'BF16']
D = 64

def need(ok, why):
    if not ok:
        raise ValueError(why)

def read(folder, name):
    data = (folder / (name + '_router.txt')).read_bytes()
    need(hashlib.sha256(data).hexdigest() == DIGEST[name], name)
    records = [s.split() for s in data.decode('ascii').splitlines()]
    start, = [i for i, row in enumerate(records) if row[:2] == ['I','sum_pair']]
    records = records[start:]
    need(len(records) == 15 and records[0][:5] == ['I','sum_pair','65537','511','4'], 'shape')
    blobs = [bytes.fromhex(records[0][5])]
    for j, (kind, number, size, payload) in enumerate(records[1:9]):
        buf = bytes.fromhex(payload)
        need((kind, int(number), int(size)) == ('P',j,len(buf)), 'packet order')
        blobs.append(buf)
    return blobs, records[9:]

def units(word):
    # Signed integer in exact bfloat16 quantum 2^-133
    sign = -1 if word & 32768 else 1
    e, m = (word >> 7) & 255, word & 127
    need(e < 255, 'nonfinite')
    return sign * (m if e == 0 else (128 + m) << (e-1))

def decode(blobs):
    q, hot, meta, cold_k, *slices = blobs
    need(struct.unpack('<64f', q) == (1,) + (0,)*63, 'query')
    def tag(b):
        return struct.pack('<I',len(b)) + b
    h = hashlib.sha256(tag(q)+tag(hot))
    page = b''.join(map(tag,blobs[2:]))
    for _ in range(511):
        h.update(page)
    need(h.hexdigest() == WIRE, 'expanded query and packet digest')
    need(len(meta)==832 and zlib.crc32(meta[:828])==int.from_bytes(meta[828:], 'little'), 'header')
    need(struct.unpack_from('<6I',meta,2)==tuple(map(zlib.crc32,blobs[3:])), 'part checks')
    need(meta[:2]==bytes([127,255]) and cold_k==bytes(12352), 'key encoding')
    need(list(map(len,slices))==[4096,2048,2048,4096,4096], 'value parts')
    # Reverse the bit-plane packing for all 8,192 cold value words.
    planes=b''.join(slices)
    cold=[]
    for i in range(8192):
        code=0
        for j in range(16):
            code=2*code+((planes[j*1024+i//8] >> (7-i%8)) & 1)
        delta=((code & 15)<<4)|((code>>8)&8)|((code>>12)&7)
        need(delta<=meta[0], 'exponent')
        cold.append((code&32768) | ((meta[0]-delta)<<7) | ((code>>4)&127))
    words = struct.unpack('<16512H',hot)
    rows = [words[i:i+D] for i in range(0,len(words),D)]
    # Four sinks then 125 trailing rows. Restore natural order with a count
    # on each of the 128 repeated rows. Exact sums ignore summation order.
    hot_rows = [(k,v,1) for k,v in zip(rows[:129],rows[129:],strict=True)]
    mids = [((0,)*D,tuple(cold[i:i+D]),511) for i in range(0,len(cold),D)]
    return hot_rows[:4]+mids+hot_rows[4:]

def common_mean(rows):
    # A group of n identical keys contributes n*exp(logit) times its
    # arithmetic value mean. If every mean equals c, the ratio is exactly c.
    counts=Counter()
    totals={}
    for k,v,count in rows:
        counts[k]+=count
        acc=totals.setdefault(k,[0]*D)
        for j,x in enumerate(v):
            acc[j]+=count*units(x)
    means={tuple(F(x,n<<133) for x in totals[k]) for k,n in counts.items()}
    return (means.pop() if len(means)==1 else None), sorted(counts.values())

def run(folder):
    blobs,old=read(folder,'original')
    blobs2,new=read(folder,'guard')
    need(blobs==blobs2, 'input drift')
    rows=decode(blobs)
    need(rows[0][0]==rows[1][0]==(0,)*D and rows[2][0]==(0x8380,)+(0,)*63,'key order')
    need([units(row[1][1]) for row in rows[:2]]==[1<<198,-(1<<198)], 'pair order')
    mean,sizes=common_mean(rows)
    need(sizes==[1,65536] and mean==(1,)+(0,)*63, 'expected common mean')
    copy=rows.copy()
    copy[1]=(rows[2][0],rows[1][1],1)
    copy[2]=(rows[1][0],rows[2][1],1)
    need(common_mean(copy)[0] is None, 'key reassignment control')
    copy=rows.copy()
    copy[1]=copy[0]
    need(common_mean(copy)[0] is None, 'sign control')
    proof=[]
    for i,(x,y) in enumerate(zip(old,new,strict=True)):
        mode,fb=i//2,1-i%2
        need(y[:9]==['R',str(mode),str(fb),'0','3','0','0','0','1'] and y[-2:]==['-','-'],'guard')
        if not fb:
            need(x==y, 'prior refusal')
            continue
        need(x[:9]==['R',str(mode),'1','1','2','0','0','1','0'], 'original')
        old_z=tuple(map(F,struct.unpack('<64d',bytes.fromhex(x[-1]))))
        need(100*sum((a-b)**2 for a,b in zip(old_z,mean,strict=True)) > sum(b*b for b in mean), 'old error')
        # Construct the actual output in each original mode and decode it.
        if mode==2:
            buf=struct.pack('<64H',0x3f80,*([0]*63))
            z=tuple(F(units(w),1<<133) for w in struct.unpack('<64H',buf))
        else:
            fmt=('<64d','<64f')[mode]
            buf=struct.pack(fmt,*mean)
            z=tuple(map(F,struct.unpack(fmt,buf)))
        need(z==mean,'exact delivery')
        proof.append(dict(case='sum_pair',mode=MODES[mode],fallback=True,old_z0=int(old_z[0]),
                          original_mode_le_hex=buf.hex(),absolute_error_bound=0,relative_error=0))
    return dict(contract='A1',wire_sha256=WIRE,rows=sum(sizes),key_group_sizes=sizes,
                common_mean=list(map(int,mean)),excluded_prior_refusals=3,negative_controls=2,certified=proof)

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
