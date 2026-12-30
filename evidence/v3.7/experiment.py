"""On-time identity audit. Detailed pricing controls are simulated separately from actual compressed reads."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from hashlib import sha256
from statistics import median
def old35(ev,op):
    # Timing model of base/previous/serve.py resident(..., cold).
    q=deque();f=op;taken=set()
    def run(t,final=False):
        nonlocal f
        while q:
            a=ev[q[0]][0]+129
            if len(q)>=32:a=min(a,ev[q[31]][0]+1)
            if final:a=min(a,t)
            s=max(f,a)
            if s>t and not final:return
            n=min(32,len(q));f=s+1+2*n
            for _ in range(n):
                i=q.popleft()
                if f<=ev[i][0]+2048:taken.add(i)
    for i,(t,x) in enumerate(ev):
        run(t)
        if len(q)<160:q.append(i)
        run(t+1)
    run(t+1,True);return taken
def single(ev,op,b,g,pin,refs,per,mode,small,cap,measured,known,old,prior,immediate=None,refcap=736):
    mem,get=setup(b,g,pin,small);total=1232+(sum(map(len,mem))if small else len(b))+3*cap//2
    need(total<=10624,'size')
    record=[None]*len(ev)
    def post(i,s,f,y):
        need(record[i]is None and ev[i][1]==y,'identity')
        if s!=f:
            need(s>ev[i][0] and f>s,'causality')
            if measured:need(get(mem,y)==refs[y],'signed')
        record[i]=s,f
    stats=route(iter(ev),op,per,cap,mode,post,refcap)
    if known:need(record==known,'independent clock')
    now=set();ys=set();cost=issued=late=mx=0;sig=sha256();m=sha256()
    for i,(t,x)in enumerate(ev):
        s,f=record[i];word=0;flag=1
        if s!=f:
            issued+=1
            if small:
                _,n,mask,_=lookup.locate(mem,x)
                cost+=4+(x//32%8)+mask+n
            else:cost+=loads(mem,x)
            if f<=t+2048:
                mx=max(mx,f-t);flag=0;now.add(i)
                word=W._slot(*refs[x])
                if refs[x][0]=='YES':ys.add(i)
            else:late+=1;flag=2
        sig.update(struct.pack('>IIHIIBQ',i,t,x,s,f,flag,word))
        if flag==0:m.update(struct.pack('>I',i))
    if old is None:old=now,ys
    v,w=old
    res=dict(mode=mode if small or mode=='raw' else mode+'_full',per=per,offers=len(ev),compressed_reads=measured,cap=cap,
        total=total,opening=op,**stats,work=stats['jobs']+per*issued,ingress=len(ev),input_B=cost+len(b)+64,output_B=8*len(now),
        served=len(now),answers=len(ys),excluded=len(now)-len(ys),late=late,refused=len(ev)-issued,max_delay=mx,
        kept=len(v&now),lost=len(v-now),lost_yes=len(w-ys),new_yes=len(ys-w),new_no=len(now-v)-len(ys-w),
        older35=len(prior),lost35=len(prior-now),lost_immediate=len(immediate-now) if immediate!=None else '',
        gain_immediate=len(now-immediate)if immediate!=None else '',success=m.hexdigest(),digest=sig.hexdigest())
    if per==2:need(not late and (not (v-now) or mode=='wider'),'prior')
    return res,(now,ys)
def run(p,regime,b,g,pin,refs):
    ev=list(traces.gen(p,regime))
    need(all(a[0]<c[0]for a,c in zip(ev,ev[1:])),'time')
    op=3+(len(b)+127)//64
    large=capacity(len(b));Q=capacity(len(b)-100)
    prior=old35(ev,op)
    rows=[]
    for k in (2,3):
        prior_mask=prior if k==2 else set()
        old=None;immediate=None
        for mode,small,cap in ([('raw',False,736),('wider',True,Q),('immediate',False,large),
                               ('immediate',True,Q),('standby',True,Q)] if k==2 else [('raw',False,736),('standby',True,Q)]):
            vals,cur=single(ev,op,b,g,pin,refs,k,mode,small,cap,int(k==2 and mode in ('raw','standby')),
                tick(ev,op,k,736)if mode=='raw'else None,old,prior_mask,immediate)
            if not old:old=cur
            if mode=='immediate' and small:immediate=cur[0]
            rows.append(dict(panel=p,trace=regime,**vals))
    print(p,regime,[(x['mode'],x['answers'],x['lost'],x['new_yes'],x['lost35'],x['held'],x['promoted'],x['terminal']) for x in rows],flush=True)
    return rows
if __name__=='__main__':
    for p in (1,2,3):
        b,g,h,r=panel(p)
        need(b==(HOME/'results'/f'{p}.bin').read_bytes(),'wire')
        for t in traces.traces:table(f'p{p}-{t}.csv',run(p,t,b,g,h,r))

