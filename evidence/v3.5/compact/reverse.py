"""Independent suffix cost audit. No encoder or bit reader imported."""
from pathlib import Path
from hashlib import sha256
import csv,json,sys
R=Path(__file__).resolve().parent
def price(v):
    if all(x==16384 for x in v):return 1
    # width = least unsigned field size for each signed interval.
    def sw(a,b):return max(0,2*b,-2*a-1).bit_length()
    tail=[10**6]*32+[0]
    for i in reversed(range(32)):
        mn=mx=v[i];m1=m2=M1=M2=0
        for e in range(i,32):
            n=e-i+1
            x=v[e]
            mn=min(mn,x);mx=max(mx,x)
            if n>1:
                f=x-v[e-1]
                m1=min(f,m1);M1=max(f,M1)
                if n>2:
                    a=f+v[e-2]-v[e-1]
                    m2=min(a,m2);M2=max(a,M2)
            bits=26+n*(mx-mn).bit_length()
            s=sw(m1,M1)
            if s<=15:bits=min(bits,26+(n-1)*s)
            if n>=2:
                u=sw(m2,M2)
                if u<=15:bits=min(bits,41+(n-2)*u)
                b=v[i];den=2*(n-1)
                pos=neg=0
                if bits>41:
                    for t in range(i+1,e):
                        r=v[t]-b-(2*(t-i)*(x-b)+n-1)//den
                        pos=max(pos,r);neg=min(neg,r)
                    s=sw(neg,pos)
                    if s<=15:bits=min(bits,41+(n-2)*s)
            tail[i]=min(tail[i],tail[e+1]+bits)
    return 1+tail[0]
def main():
    results=json.loads((R/'results.json').read_bytes())
    cases=0
    for tag,row in results.items():
        path=R.parent/'parent/paired' if tag=='dev' else R.parent/'fresh'/tag
        b=(R/(tag+'.bin')).read_bytes()
        if sha256(b).hexdigest()!=row['sha256']:raise ValueError(tag)
        truth={}
        for r in csv.DictReader((path/'calls.csv').read_text().splitlines()):
            truth.setdefault(r['name'],{})[int(r['q'])]=(r['result'],list(map(lambda a:int(a,16),r['words'].split())))
        offsets=232
        for i,d in enumerate(csv.DictReader((path/'costs.csv').read_text().splitlines())):
            table=truth[d['name']]
            arr=[table[x] for x in sorted(table)]
            mask=sum((lab=='IMPOSSIBLE')<<j for j,(lab,w)in enumerate(arr))
            off=int.from_bytes(b[40+2*i:42+2*i],'little')
            if 232+(off&32767)!=offsets or bool(off&32768)!=bool(mask):raise ValueError('offset')
            if mask:
                if mask!=int.from_bytes(b[offsets:offsets+4],'little'):raise ValueError('mask')
                offsets+=4
            total=0
            for col in zip(*(v for lab,v in arr)):
                total+=price([16383-(x&32767) if x>>15 else 16384+x for x in col]);cases+=1
            offsets+=(total+7)//8
        if len(b)!=offsets:raise ValueError('wire length')
    if cases!=1536:raise ValueError('cases')
    print('Compact suffix price PASS',cases)
if __name__=='__main__':main()
