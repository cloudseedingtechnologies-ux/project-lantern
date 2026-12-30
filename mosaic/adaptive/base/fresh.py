"""New four-lane physical challenges for the Compass multi-site study."""
from pathlib import Path
from hashlib import shake_256,sha256
from collections import Counter
import sys,json,csv
HERE=Path(__file__).resolve().parent
C=json.loads((HERE/'shoal.json').read_bytes())
def check(x):
    if not x: raise ValueError("challenge invariant")
class Draw:
    def __init__(self,s,n):
        raw=bytes.fromhex(s) if isinstance(s,str) else s
        check(len(raw)==32)
        self.data=shake_256(b"Mosaic-study-1/"+raw+bytes([n])).digest(131072)
        self.i=0
    def pick(self,n):
        self.i+=4
        check(0<n<2**32 and self.i<=len(self.data))
        return (int.from_bytes(self.data[self.i-4:self.i],"little")*n)>>32
    def mix(self,a):
        a=list(a)
        for i in range(len(a)-1,0,-1):
            j=self.pick(i+1)
            a[i],a[j]=a[j],a[i]
        return a
    def sign(self):return 1-2*self.pick(2)
def pack(rows):
    check(len(rows)==2048 and all(len(row)==6 and max(map(abs,row))<=128 for row in rows))
    return b''.join(sum((v+128)<<(9*i) for i,v in enumerate(row)).to_bytes(7,'little') for row in rows).ljust(20480,b'\0')
def make(s,n):
    family=('spread','tiny','edge','tie','stress')[n//12]
    j=n%12
    r=Draw(s,n-n%2 if family=='edge' else n)
    m=2<<((j//2 if family=='edge' else j)%4)
    orig=r.mix(range(-128,129))
    ys=orig[:4]
    swapped=(j//2 if family=='edge' else j+j//4)%2
    sy=r.sign()
    sx=r.sign()
    def rot(x,y):return (sy*y,sx*x) if swapped else (sx*x,sy*y)
    keys=r.mix(range(256))
    moves={}
    if family=='tie':
        # Two opposite parities move from one strip to the same new key.
        for k,h in enumerate(r.mix(range(128))[:m//2]):
            src=ys[r.pick(4)]
            for i in (2*h,2*h+1):
                moves[i,src]=(h-64,orig[4+k])
    else:
        for k,i in enumerate(keys[:m]):
            src=ys[r.pick(4)]
            # Tiny and edge preserve the long coordinate. Spread also
            # allows changing both keys and merging destinations.
            if family in ('spread','stress'):
                dest=(keys[2*m+k//2]-128,orig[4+k//2]) if j%3==0 else (r.pick(257)-128,orig[4+k])
            else:
                dest=(i-128,orig[4+k])
            moves[i,src]=dest
    check(len(moves)==m and len({x for x,y in moves})==m)
    if family=='tiny':
        lanes=[]
        for name in ('H','X','L','W'):
            a=r.pick(129)
            lanes.append([0]*a+C[name]+[0]*(128-a))
    elif family=='edge':
        lanes=[p.copy() for p in C['Shoal']]
        delta=(105,112,119,128)[r.pick(4)]
        for k,v in enumerate(C['H']):
            lanes[2][delta+k]-=(n%2)*v
    elif family=='tie':
        lanes=[[128+((i+q)%2)+(q//2) for i in range(256)] for q in range(4)]
    else:
        lanes=[[r.pick(401)-200 for _ in range(256)] for t in range(4)]
    order=r.mix(range(4))
    signs=[r.sign() for _ in order]
    rows=[]
    for y in ys:
        for i in range(256):
            x1,y1=moves.get((i,y),(i-128,y))
            if family=='stress' and j%2==0 and y==ys[3]:
                y1=orig[6+(i%32)]
            totals=[signs[k]*lanes[k][i] for k in order]
            if family=='stress' and j%2==1:
                totals=[r.pick(401)-200 for _ in order]
            first=[max(-128,z-128)+r.pick(257-abs(z)) for z in totals]
            rows.extend((rot(x1,y1)+tuple(first),rot(x1,y1)+tuple(z-v for z,v in zip(totals,first))))
    fixed=[(1,0),(-1,0),(0,1),(0,-1),(3,-5),(-3,5),(7,9),(-9,-7)]
    if family=='tie':
        fixed=[(0,v) for v in (-15,-11,-3,-1,1,3,11,15)]
    grid=[(a,b) for a in range(-16,17) for b in range(-16,17) if 1<=abs(a)+abs(b)<=16 and (a,b) not in fixed]
    qs=r.mix(rot(a,b) for a,b in fixed+r.mix(grid)[:8])
    check(len(set(qs))==16)
    return 'ms%02d'%n,family,pack(r.mix(rows)),qs
def cases(seedhex):
    for n in range(48):yield make(seedhex,n)
def extra(seedhex):
    for n in range(48,56):yield make(seedhex,n)
def main(seedhex,out):
    sys.path.insert(0,str(HERE))
    import referee as R
    out=Path(out)
    out.mkdir(exist_ok=False)
    qs=[];truth=[];seen=set();c=Counter();edges={}
    with (out/'wires.bin').open('xb') as f:
        for sid,group,w,queries in [*cases(seedhex),*extra(seedhex)]:
            f.write(w)
            h=sha256(w).hexdigest()
            check(h not in seen)
            seen.add(h)
            rows=R.unpack(w)
            for i,(a,b) in enumerate(queries,1):
                q=dict(id=sid,family=group,wire=h,index=i,a=a,b=b)
                qs.append(q)
                bank=R.grouped(rows,a,b)
                # A two-sided interval around exactly 1 cannot be rounded
                # outward to width one decimal tick. Recover that identity.
                p=1280
                d,N=R.boxes(bank,p)
                v=R.nearest(d,N,bank)
                if v is not None and not any(x&32767 for x in v) and R.squares(N)[0]>0:
                    check(R.certify(d,N,v)[0]=='IMPOSSIBLE')
                    ans,words,l,u='IMPOSSIBLE',R.textwords(v),9*R.DEC//10,9*R.DEC//10
                else:
                    (ans,words,l,u,p),_,_=R.compute(rows,a,b)
                ties=0
                for t,v in enumerate(words.split(),1):
                    x=int(v,16)&32767
                    k=next(iter(bank.values()))
                    if any(2*abs(k[t])*R.UNIT==128*k[0]*(R.POS[x]+R.POS[y])
                           for y in (x-1,x+1) if 0<=y<len(R.POS)):
                        ties+=int(all(r[t]*k[0]==r[0]*k[t] for r in bank.values()))
                if group=='edge':
                    key=(int(sid[2:])//2,a,b)
                    edges.setdefault(key,[]).append((words,ans))
                c[group+'.'+ans]+=1
                c[group+'.tie_lanes']+=ties
                truth.append(dict(q,truth=ans,nearest=words,gap_lo=l,gap_hi=u,precision=p,tie_lanes=ties))
    c['edge.opposite_pairs']=sum(x[0]==y[0] and x[1]!=y[1] for x,y in edges.values())
    check(len(qs)==896)
    for name,records in [('requests.csv',qs),('oracle.csv',truth)]:
        with (out/name).open('x',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
    (out/'summary.json').write_text(json.dumps(c,sort_keys=True,indent=2)+'\n')
    print(json.dumps(c,sort_keys=True))
if __name__=='__main__':main(*sys.argv[1:])
