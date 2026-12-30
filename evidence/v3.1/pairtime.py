"""Post hoc paired end-to-end handoff including a final full readback in both arms."""
import sys,hashlib,time,csv,statistics,json
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from defer import export,sizes,Flat,C,E,need
def once(raw,m,b,order,post):
    start=time.process_time_ns()
    need(E.branch.compact.steps()==E.branch._STEPS,'public')
    u=hashlib.sha256(raw).digest()
    pk=E.pack(raw,m)
    a=Flat(u,1,'flat',m) if post else C.Cache(u,b,'lazy',m)
    ans=[]
    for q in order:ans.append(a.step(q,lambda j:E.run(pk,m,j))[0])
    if post:
        a=export(a,b,m,u)[0] # includes full readback
    else:need(a.all()==dict(zip(order,ans,strict=True)),'full readback')
    dt=time.process_time_ns()-start
    return ans,a.image+a.root,dt
def run():
    cases=list(E.inputs());truth=E.truth()
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('rep method block uid first inline_ns deferred_ns frame_bytes sha256'.split())
    arms=[(m,b)for m in E.methods for b in sizes]
    for rep in range(3):
        for i,(_,name,u,raw,order)in enumerate(cases if rep%2==0 else cases[::-1]):
            j=(i+5*rep)%len(arms)
            for z,(m,b)in enumerate(arms[j:]+arms[:j]):
                first=(i+z+rep)%2
                out={k:once(raw,m,b,order,k)for k in [first,1-first]}
                need(out[0][:2]==out[1][:2] and out[0][0]==[truth[u][q]for q in order],'paired replay')
                p=out[0][1]
                w.writerow([rep,m,b,u,first,out[0][2],out[1][2],len(p),E.h(p)])
def check():
    cases=list(E.inputs());truth=E.truth()
    times={};pins={}
    for r in csv.DictReader((R/'timings/paired.csv').read_text().splitlines()):
        key=(r['uid'],r['method'],int(r['block']));rep=int(r['rep'])
        need(key+(rep,)not in times,'duplicate')
        times[key+(rep,)]=tuple(int(r[k+'_ns'])for k in ('inline','deferred'))
        pin=(int(r['frame_bytes']),r['sha256'])
        need(pins.setdefault(key,pin)==pin,'unstable')
    need(len(times)==3456,'missing')
    out={}
    for m in E.methods:
        for b in sizes:
            s=[[0]*3,[0]*3];n=0
            for _,name,u,raw,order in cases:
                f=Flat(bytes.fromhex(u),1,'flat',m);a=C.Cache(bytes.fromhex(u),b,'lazy',m)
                for q in order:
                    for t in (a,f):need(t.step(q,truth[u].__getitem__)[0]==truth[u][q],'cached')
                e=export(f,b,m,bytes.fromhex(u))[0]
                wire=a.image+a.root
                need(wire==e.image+e.root and pins[u,m,b]==(len(wire),E.h(wire)),'paired pin')
                n+=len(wire)
                for r in range(3):
                    for j,y in enumerate(times[u,m,b,r]):s[j][r]+=y
            out[m+'_'+str(b)]={'frame_bytes':n,'live_ns':s[0],'export_ns':s[1],
                'median_inline_ns':statistics.median(s[0]),'median_deferred_ns':statistics.median(s[1])}
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':
    if sys.argv[1:]==['--clock']:run()
    else:check()
