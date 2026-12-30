"""Small fixed controls. No experiment data and no candidate code."""
from hashlib import sha256
from math import comb
from pathlib import Path
import json,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ref


def wire(rows):
    """Fixture encoder with a descending closure and little-endian bit strings."""
    groups = {}
    for k,*v in rows:
        g = groups.setdefault(k,[0,0,0,0,0])
        g[:] = [x+y for x,y in zip(g,[1]+v)]
    n = len(groups)
    base = groups[min(groups)]
    zero = sum(1 << i for i in range(4) if not any(r[i+1] for r in groups.values()))
    prop = sum(1 << i for i in range(4)
               if all(r[i+1]*base[0] == r[0]*base[i+1] for r in groups.values()))
    prefix = struct.pack('<HBB',n,zero,prop)
    plans = []
    for sign in [-1,1]:
        todo = {i*sign for i in groups if i*sign > 1}
        triples = []
        for a in range(128,1,-1):
            if a in todo:
                i,j = a//2,(a+1)//2
                triples.append(bytes((a,i,j)))
                todo.update([i,j])
        plans.append(b''.join(reversed(triples)))
    fields = []
    for k in sorted(groups):
        d,*v = groups[k]
        fields += [(k+128,9),(d,12)]+[(x,20) for x in v]
    bits = ''.join(format(v%(1<<b),'0%db'%b)[::-1] for v,b in fields)
    payload = bytes(int(bits[i:i+8][::-1],2) for i in range(0,len(bits),8))
    branch = prefix+bytes(len(s)//3 for s in plans)+b''.join(plans)+payload
    line = prefix+bytes(2)+payload
    return branch.ljust(15872,b'\0'),line.ljust(15872,b'\0'),(len(branch),len(line))


def physical(rows):
    return b''.join(struct.pack('<5h',*r) for r in rows)


def invalid(*args):
    try:
        ref.assess(*args)
    except ValueError:
        return 1
    raise ArithmeticError('bad input accepted')


def check(name,rows):
    raw = physical(rows)
    b,l,size = wire(rows)
    ans = ref.assess(raw,b,l)
    ref.need(set(ans)==set(range(-16,17))-{0},name,'coverage')
    return ans, dict(prefix_bytes=size,marked=[q for q in sorted(ans) if ans[q][1]==498],
                     raw=sha256(raw).hexdigest(),branch=sha256(b).hexdigest(),line=sha256(l).hexdigest(),
                     centers=sha256(json.dumps(ans,sort_keys=True).encode()).hexdigest())


def run():
    t = ref._tables()
    report = {'signed_queries':len(t),'direct_exponent_arguments':ref._floor.cache_info().currsize}
    ref.need(report['direct_exponent_arguments']==1913,'distinct products')
    report['low_floor_grid_sha256'] = sha256(b''.join(
        x.to_bytes(32,'little') for q in range(1,17) for x in t[q][0])).hexdigest()
    report['step_bytes_sha256'] = sha256(b''.join(
        ref._floor(q).to_bytes(83,'little') for q in range(1,17))).hexdigest()
    allzero = [(-128,128,81,19,-7),(-128,-128,-81,-19,7)]*1024
    res,report['allzero'] = check('allzero',allzero)
    ref.need(set(res.values()) == {((0,)*4,102,15)},'zero')
    extreme = [(128,128,-128,1,0)]*2048
    res,report['extreme'] = check('extreme',extreme)
    ref.need(set(res.values()) == {((1<<235,-1<<235,1<<228,0),102,8)},'constants')
    dense = [(i%257-128,(91*i)%257-128,127,(i**2)%257-128,0) for i in range(2048)]
    res,report['dense'] = check('dense',dense)
    ref.need(report['dense']['prefix_bytes']==(4013,3251),'full schedule')
    res2,_ = check('reversed',dense[::-1])
    ref.need(res==res2,'grouping')
    # All keys have the same exact ties on lanes 1 and 2, but the physical values differ.
    ties = [(k,64,63,64,127) for k in [-71,83,128] for _ in range(64)]
    ties += [(-71,65,64,66,128) for _ in range(16)]
    ties += [(-71,64,63,64,127) for _ in range(48)]
    ties += [(k,65,64,66,128) for k in [83,128] for _ in range(16)]
    ties += [(k,64,63,64,127) for k in [83,128] for _ in range(48)]
    ties += [(0,65,64,66,128)]*208+[(0,64,63,64,127)]*1456
    res,report['ties'] = check('ties',ties)
    ref.need(set(res.values())=={(tuple(i << 225 for i in (513,505,514,1017)),102,0)},'ties')
    # The weighted numerator in the first lane is 2*(exp(q/512)-1)^13.
    peak = []
    for i in range(14):
        n = 2*comb(13,i)
        while n:
            a = min(128,n)*(1 if i%2 else -1)
            peak.append((i,a,0,-a,0))
            n -= abs(a)
    peak += [(0,)*5]*(2048-len(peak))
    res,report['cancellation'] = check('cancellation',peak)
    for q in [-1,1]:
        x,f,m = res[q]
        ref.need(f==498 and m==10 and x[0]*q>0 and -x[2]*q>0,'marked',q)
    # Direct synthetic rational contacts outside the physical population.
    D = 1 << 260
    R = 1 << 680
    small = 1 << (260-127)
    large = 1 << (680-127)
    n = (small,-small,0,D)
    h = (large+1,-large,0,R)
    fixed = ref._ordinary(n,D,h,R,0,0)
    ref.need(fixed==(1<<101,-1<<101,0,1<<228),'uncertain')
    high = (large+(1<<100),-large+(1<<100),-(1<<100),R)
    fix = ref._ordinary(n,D,high,R,0,0)
    ref.need(fix==((1<<101)+1,1-(1<<101),-1,1<<228),'Q656 side',fix)
    alt = ref._ordinary((small+(1<<26),-small+(1<<26),-(1<<26),D),D,h,R,0,0)
    ref.need(alt==fix,'Q250 side')
    report['rational_controls']=3
    # Alter each header field, each schedule side, all wire fields, unused bits and padding.
    rows = [(-5,11,-2,7,3),(91,0,-71,7,5)]*1024
    data = physical(rows)
    b,l,(nb,nl) = wire(rows)
    ref.assess(data,b,l)
    count = 0
    for branch,buf,size in [(True,b,nb),(False,l,nl)]:
        start = 6+3*(buf[4]+buf[5])
        bits = {8*i for i in range(start)}
        bits.update(8*start+x for x in [0,9,21,41,61,81,101,110,122,142,162,182,201,202])
        bits.update([size*8,512*8,15872*8-1])
        for pos in sorted(bits):
            x = bytearray(buf)
            x[pos//8]^=1 << (pos%8)
            count += invalid(data,bytes(x) if branch else b,l if branch else bytes(x))
    count += invalid(data,l,b)
    count += invalid(data,b[:-1],l)
    count += invalid(data,b,l+b'\0')
    count += invalid(data,b,bytearray(l))
    count += invalid(data,bytearray(b),l)
    count += invalid(bytearray(data),b,l)
    count += invalid(data[1:],b,l)
    count += invalid(data+b'X',b,l)
    count += invalid(data[:-2]+struct.pack('<h',-129),b,l)
    count += invalid(struct.pack('<h',129)+data[2:],b,l)
    count += invalid(physical(dense),b,l)
    report.update(status='PASS',malformed_rejected=count)
    return report


if __name__ == '__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))

