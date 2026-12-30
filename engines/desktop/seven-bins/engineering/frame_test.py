"""Round-trip and negative controls for the offline enumerative bank codec."""
from pathlib import Path
import sys,os,math,time,hashlib,random,json,statistics
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'engineering'),str(ROOT/'scripts'),str(ROOT/'theory')]
import composition as c,packed_bank as p,wide,stream
from intake import need,sha,dump
from math import comb

def order_reference(frame):
    # Independent parse of the stored bit fields and a direct combinadic rank from the state.
    n,status,bank=frame
    header=(1 if n>64512 else 0)|(status<<1)|((n-64513 if n>64512 else n)<<9)
    bits=19 if n>64512 else 25
    separator=-1
    code=rank=lows=0
    slot=0
    for j,col in enumerate(bank):
        d=col[0]
        values=[]
        for i,t in enumerate(col[1:]):
            digit,r=divmod(t+(d<<133),1<<134)
            lows|=r<<(134*(64*j+i))
            values.append((digit,i))
        values.sort()
        for q,(digit,i) in enumerate(values):
            code=code*(64-q)+sum(i>v for _,v in values[q+1:])
            slot+=1
            rank+=comb(separator+1+digit+q,slot)
        slot+=1
        separator+=65+d
        rank+=comb(separator,slot)
    y=header|(lows<<bits)|(code<<(bits+60032))|(rank<<(bits+60032+2072))
    return y.to_bytes(16445,"little")

def states():
    r=random.Random(1680177)
    for it,n in enumerate((0,1,2,7,2048,32768,64511,64512,64513,65024,65535,65536)):
        count=[n//7+int(i<n%7) for i in range(7)]
        b=[]
        for j,t in enumerate(count):
            d=t<<144
            x=d<<133
            choose=[0,-x,x,max(0,x-1),min(0,-x+1),r.randint(-x,x)]
            vs=[r.choice(choose) if i%3==0 else r.randint(-x,x) for i in range(64)]
            b.append((d,*vs))
        yield (n,it*23,tuple(b))
    for slot in (0,6):
        for s in (-1,1):
            x=s<<293
            yield (65536,255,tuple((1<<160,)+64*(x,) if j==slot else (0,)*65 for j in range(7)))
    for k in range(3):
        rows=[[-r.randrange(145),j,[r.randrange(16257)|(r.getrandbits(1)<<15) for _ in range(64)],r.randrange(1,250)] for j in range(7) for _ in range(4)]
        yield (sum(z[3] for z in rows),0,stream.build(rows))

def main(timing):
    sizes=[]
    for count,hb in [(64512,25),(65536,19)]:
        sizes.append(hb+60032+2072+(comb((count<<144)+455,455)-1).bit_length())
    need(max(sizes)<=16445*8 and c.PERM_BITS==2072,"rank budget")
    r=random.Random(1520)
    for n in (1,2,4,8,16,25,50,70,200,455):
        for limit in (n,n+1,n+20,n+1234,(1<<160)+n):
            for a in (n-1,limit-1,r.randrange(n-1,limit)):
                q=comb(a,n)
                for v in {q,comb(a+1,n)-1}:
                    w=v*math.factorial(n)
                    digit,fall=c.choose_digit(w,n,limit)
                    need(digit==a and fall==q*math.factorial(n),"digit")
    rom=wide.provision()
    need(rom==(ROOT/'scripts/wide.bin').read_bytes(),"image")
    raw=hashlib.sha256()
    seen=compared=0
    times=[]
    for state in states():
        a=time.process_time_ns()
        blob=c.pack(state)
        b=time.process_time_ns()
        new=c.unpack(blob)
        d=time.process_time_ns()
        times.append([b-a,d-b])
        need(new==state and blob==order_reference(state),"round trip or reference")
        for tag in ("shift","mixed"):
            _,_,un=p.unpack(p.pack(state,tag),tag)
            need(tuple(map(tuple,un))==state[2],tag)
        raw.update(blob)
        seen+=1
        if state[0]:
            t=(1,1<<149,-(1<<149),0)[seen%4]
            need(wide.decide(new[2],t,rom)==wide.decide(state[2],t,rom),"query")
            compared+=1
    invalid=[]
    for blob in (bytes(c.SIZE-1),bytes(c.SIZE+1),bytes([255])*c.SIZE,
                 (65535<<9).to_bytes(c.SIZE,'little'),(1<<(25+60032)).to_bytes(c.SIZE,'little')):
        try:
            c.unpack(blob)
        except ValueError as why:
            invalid.append(str(why))
        else:
            raise ValueError("bad frame accepted")
    if timing:
        dump(timing,dict(per_state_cpu_ns=times,median_cpu_ns=list(map(statistics.median,zip(*times))),python=sys.version))
    print(json.dumps(dict(frames=seen,query_checks=compared,upper_bits=sizes,frame_bytes=c.SIZE,sha256=raw.hexdigest(),invalid=invalid),sort_keys=True,indent=2))
if __name__=="__main__":
    os.umask(0o077)
    main(Path(sys.argv[1]) if len(sys.argv)>1 else None)
