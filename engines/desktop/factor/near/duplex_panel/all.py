"""Universal control checks of the fixed book, without a seed or reader imports."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from witness import H,enclose,need,packet,check,digest
F=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2)
def basis(n):
    p={0:1}
    for k in F[:n]:
        a=dict(p)
        p={}
        for j,u in a.items():
            p[j]=p.get(j,0)-u
            p[j+k]=p.get(j+k,0)+u
    return [p.get(i,0)for i in range(1+max(p))]
P=[basis(i)for i in (33,34)]
den=1<<320
def ratio(c,weights,m):
    x=y=0
    for v,(a,b)in zip(c,weights):
        x+=min(v*a,v*b);y+=max(v*a,v*b)
    return min((x<<446)//q for q in m),max(-((-y<<446)//q)for q in m)
def limits():
    t={}
    for q in range(-16,17):
        if not q:continue
        w=[enclose(q*k)for k in range(-128,128)]
        m=tuple(8*sum(z)for z in zip(*w))
        r=[]
        for p in P:
            # Magnitude of a shifted signal is monotone with its offset.
            weights=w if q<0 else w[-len(p):]
            r.append(max(map(abs,ratio(p,weights,m))))
        t[q]=w,m,r
    return t
def triple(src):
    need(max(abs(k)for p in P for k in p)<=84,'capacity')
    log=[];lookup=limits()
    for far,bucket in enumerate(src,3):
        for ix,duo in enumerate(bucket):
            for position,c in enumerate(duo):
                need(len(c)==256 and max(map(abs,c))<=920,'coefficient')
                for q,(w,m,(a,b)) in lookup.items():
                    l,h=ratio(c,w,m)
                    need(l*h>0,'sign')
                    mn=min(abs(l),abs(h))-max(a,b)
                    mx=max(abs(l),abs(h))+max(a,b)
                    if q in (1,-1,2,far):
                        need(4*mn>den and mx<16*den,'small')
                    else:need(mn>16*den,'large')
                    if q!=2:continue
                    need(2*l>den and h<den,'nearest')
                    left=4*(200*den*l-100*den*den-99*h*h)-198*(a*a+b*b)
                    right=4*(200*den*h-100*den*den-99*l*l)
                    low=left>>400;high=-((-right)>>400)
                    need((low>0 if position==0 else high<0)and max(abs(low),abs(high))<1<<134,'margin')
                    fields=[]
                    for p0 in P:
                        for k in range(257-len(p0)):
                            x,y=ratio(p0,w[k:],m)
                            for u,v in [(l+x,h+y),(l-y,h-x)]:
                                need((u>>206)==(v>>206) and ((-u)>>206)==((-v)>>206),'field determined')
                                fields.extend([u>>206,-v>>206])
                    if not position:previous=fields
                    else:need(fields==previous,'matched')
                    log.append((far,ix,position,low,high))
    return log
def reflected(src):
    report=[]
    for index,(n,duo)in enumerate(src):
        need(sum(n)==2048 and n==n[::-1],'symmetric')
        masks=[];both=[]
        for left in range(-128,129-len(n)+1):
            packets=[];rows=[]
            for c in duo:
                need(all(abs(a)<=128*b for a,b in zip(c,n)),'capacity')
                g=[(left+j,[b,a,a,-a,-a])for j,(a,b)in enumerate(zip(c,n))]
                p,_=packet(g,(-2,-1,1,2))
                packets.append(p)
                rows.append([check(g,q)['decision']for q in (-2,-1,1,2)])
            need(packets[0]==packets[1],'physical equality')
            need(rows[0][0]!=rows[0][-1] and rows[0]==rows[1][::-1],'paired')
            masks.append(digest(packets[0]));both.append(rows)
        report.append(dict(i=index,positions=len(masks),distinct=len(set(masks)),votes=both[0]))
    return report
def main():
    b=(H/'data.json').read_bytes()
    need(digest(b)=='78cd74ef4a30fb36ad48424576b9a4cce148f7e7734cbd6264ce91a6cb6d580a','input')
    raw=json.loads(b)
    return dict(status='PASS',Q240=triple(raw['three']),reflected=reflected(raw['opposite']))
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
