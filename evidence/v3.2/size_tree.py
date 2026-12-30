"""Exploratory exact length calculation. Emit only the winning frame."""
import sys,csv,time,io,statistics,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import adapt as A,core as L
from core import need,C
B=C.SIZES
def lengths(d):
    # summary = n, first, last, bit widths, number of tiny rows, any HOLD
    out={w:76+96//w for w in B}
    edges=0
    def fold(start,w):
        nonlocal edges
        if w==1:
            if L.Q[start] not in d:return None
            t,v=d[L.Q[start]]
            held=t=='HOLD'
            codes=tuple(C.code(a) for a in v) if not held else (0,)*4
            r=(1,codes,codes,(0,)*4,int(not held and C.small(v)),held)
        else:
            left=fold(start,w//2);right=fold(start+w//2,w//2)
            if left is None and right is None:return None
            if not left or not right:r=left or right
            else:
                a,x,y,k,u,h=left
                b,p,q,l,v,f=right
                widths=[]
                for i in range(4):
                    z=p[i]-y[i]
                    vbits=(2*z if z>=0 else -2*z-1).bit_length()
                    widths.append(min(15,max(k[i],l[i],vbits)))
                edges+=1
                r=(a+b,x,q,widths,u+v,h or f)
        n,_,_,k,t,hold=r
        raw=(1+60*n+7)//8
        delta=(77+(n-1)*sum(k)+t+7)//8
        out[w]+=raw if n==1 or hold else min(raw,delta)
        return r
    top=fold(0,32)
    need(top[0]==len(d) and edges==len(d)-1,'edges')
    return out
def select(f,u):
    d=A.decode(f);y=lengths(d);sz={0:len(f.image)+32,**y}
    w=min(sz,key=sz.get)
    a=A.export(f,w,L.S,u)[0] if w else f
    need(len(a.image)+32==sz[w],'selected size')
    return a,sz
def inputs():
    labels={}
    for r in csv.DictReader((R/'fresh/truth.csv').read_text().splitlines()):
        labels.setdefault(r['raw'],{})[int(r['q'])]=r['verdict'],tuple(int(w,16) for w in r['words'].split())
    for a,b in zip(*(csv.DictReader((R/f).read_text().splitlines()) for f in ('sizes.csv','snapshots.csv')),strict=True):
        need(all(a[k]==b[k]for k in ('raw','order','horizon','name')),'keys')
        u=bytes.fromhex(a['raw']);d=labels[a['raw']]
        f=A.Flat(u,1,'flat',L.S)
        seq=dict(L.schedules(tuple(d)))[a['order']][:int(a['horizon'])]
        for q in seq:f.step(q,d.__getitem__)
        yield u,f,a,b
def run():
    count=edges=loads=emitted=hashes=bytesout=totalframes=total3=total6=0
    chosen=[]
    for u,f,a,b in inputs():
        obj,z=select(f,u)
        need(all(z[w]==int(a['b'+str(w)if w else 'flat'])for w in z),'sizes')
        need(L.h(obj.image+obj.root)==b['sha256'],'same export')
        count+=1
        if a['order']=='draw' and a['horizon']=='32':
            chosen.append((u,f))
            edges+=31
            emit=int(obj is not f)
            loads+=z[0]*(1+emit)+min(z.values())*emit
            emitted+=emit;hashes+=1+4*emit
            bytesout+=min(z.values())*emit
            totalframes=max(totalframes,z[0]+min(z.values())*emit)
            total3+=sum(z[i]for i in (8,16,32))
            total6+=sum(z[i]for i in B)
    need(len(chosen)==96 and count==2304,'count')
    tests=0
    for i in range(33):
        u=bytes(32);f=A.Flat(u,1,'flat',L.S)
        for n,q in enumerate(L.Q):
            v=('HOLD',None) if n==i else ('YES',((0xbf80 if (n//4)%2 else 0x3f80),)*4)
            f.step(q,lambda t:v)
        obj,z=select(f,u)
        for w in B:
            need(z[w]==len(A.export(f,w,L.S,u)[0].image)+32,'stress')
            tests+=1
        if i==32:need(min(z,key=z.get)==4,'B4')
    if '--clock' in sys.argv:
        out=csv.writer(sys.stdout,lineterminator='\n')
        out.writerow(['round','method','cpu_ns','elapsed_ns'])
        actions=[('fold',select),('three',lambda f,u:A.choose(f,L.S,u)),('six',lambda f,u:A.choose(f,L.S,u,B))]
        for i in range(12):
            for m,call in actions[i%3:]+actions[:i%3]:
                begin=time.perf_counter_ns();t=time.process_time_ns()
                for u,f in chosen:call(f,u)
                out.writerow([i,m,time.process_time_ns()-t,time.perf_counter_ns()-begin])
        return
    print(json.dumps(dict(snapshots=count,sizes=count*6,control_sizes=tests,
        draw32=dict(edge_visits=edges,reads=loads,writes=bytesout,hashes=hashes,candidates=emitted,
        peak_frames=totalframes,three_writes=total3,six_writes=total6)),indent=2))
if __name__=='__main__':run()
