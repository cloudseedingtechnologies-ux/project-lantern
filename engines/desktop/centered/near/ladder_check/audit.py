"""Independent arithmetic and decision validation. Reads original data. No writes."""
from pathlib import Path
import functools,math,sys,os,json,hashlib
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from source import original,need,reconstruct,canonical,identity
from matched import cases
from contacts import confluent
from widths import profile
from ledger import table
from filters import EDGE,sign,ordinary,quotient,shared
TRIAL='63ddaaf72fa1bf7fbc31fd8ec49e5d3304fcd767da189e2db735f9c665222308'
OLD={'Full':(),'Defer':(),'Early40':(40,),'Early56':(56,),'Ladder':(40,56)}
EVERY={**OLD,'Plain54':(40,54),'Sharp54':(40,54),'Guard':(40,54,56),'Shared':(40,54,56),'Single':None,'Double':None}
DIRECT=('margin','tiny','nearest','distance')
def direct(f,a,k,m):
    # Unbounded integer evaluation. No parity pairing, no state clamping.
    # (m! Q^m) sum_j f_j sum_(r<=m) ((j-6)a/Q)^r/r!.
    q=1<<k
    v=0;t=1
    for r in range(m,-1,-1):
        v+=t*sum(x*((j-6)*a)**r for j,x in enumerate(f))
        t*=r*q
    return v
def threshold(f,a,k,m,mode):
    height=sum(map(abs,f))
    b=(6*a).bit_length();extra=0
    if mode in ('Sharp54','Guard','Shared') and m==54:
        extra=64-((6*a*64+(1<<b)-1)//(1<<b))
    e=(m+1)*b-(m.bit_length()-1)-extra
    unit=a**m if mode in ('Single','Double')else 1
    if mode in ('Single','Double'):e=(6**m).bit_length()+b-5
    h=height<<e
    # Exact outward remainder after scaling by m! Q^(m+1).
    q=1<<k
    lhs=h*unit*(m+1)*((m+2)*q-6*a)
    rhs=height*(6*a)**(m+1)*(m+2)*q
    need(lhs>=rhs,'unsafe remainder')
    return h,unit
def verify(f,a,k,n,near,mode,rec,truth):
    m,x,tau,s=rec
    if m==n and mode not in ('Single','Double'):mode='Full'
    h,u=threshold(f,a,k,m,mode)
    t=truth(m)
    if mode in ('Single','Double'):
        need(u*x==t,'rescaled state')
    else:need(x==max(-EDGE,min(EDGE,t)),'exact state')
    need(h==tau,'threshold')
    z=(t<<k)
    need(s==(1 if z>u*h else -1 if z< -u*h else 0),'strict decision')
    need(s==(1 if x<<k>h else -1 if x<<k< -h else 0),'bounded decision')
    return m<n and (s==1 or (s==-1 and near))
def compute(name,d):
    f=d['f'];a=d['a'];k=d['k'];n=d['m'];near=d['near']
    if not n:return [],'wide',0,0,0
    if name!='Full'and d['rule'] in DIRECT:return [],'direct',0,0,0
    if name=='Shared':
        rec,m=shared(f,a,k,n,near)
        path='completed' if m==n else 'early'
        if len(rec)>1:path+='_after_retry'
        products=3*m+1+len(rec)+int(any(r[0]==54<n for r in rec))
        return rec,path,products,0,0
    if EVERY[name]is not None:
        rec,m=ordinary(f,a,k,n,near,EVERY[name],name in ('Sharp54','Guard'))
        path='completed' if m==n else 'early'
        if len(rec)>1:path+='_after_retry'
        return rec,path,7*m+12+len(rec),0,0
    pair=name=='Double'
    rec,j,why=quotient(f,a,k,n,near,pair)
    # Count 6a, one threshold slot per check, and both attempted and failed exact divisions.
    divs=j//2 if pair else j
    prods=(1+len(rec))+(1+3*divs if pair else j)
    if why=='pass':return rec,'exact',prods,divs,j
    final,m=ordinary(f,a,k,n,near,())
    return rec+final,'fallback_'+why,prods+7*m+13,divs,j
def evaluate(d,acc):
    results={}
    f=d['f'];a=d['a'];k=d['k'];n=d['m'];near=d['near'];status=d['status']
    truth=functools.lru_cache(None)(lambda m:direct(f,a,k,m))
    sharp=None
    for name in EVERY:
        count=acc.setdefault(name,Counter())
        rec,path,prod,divs,j=compute(name,d)
        if name=='Guard':sharp=rec
        if name=='Shared':need(sharp==rec,'shared proof')
        out=status
        m=len(rec) and rec[-1][0]
        if rec:
            for i,record in enumerate(rec):
                mode='Full'if record[0]==n else name
                ok=verify(f,a,k,n,near,mode,record,truth)
                need((i==len(rec)-1)==(ok or record[0]==n),'stop position')
            if m==n:
                need([a,k,*rec[-1][1:]]==list(d['proof']),'terminal state')
            else:
                out='YES' if rec[-1][3]>0 else 'NO'
                need(out==status,'retained')
        if name in OLD and 'policies'in d:
            need([out,path,m,len(rec),prod]==d['policies'][name],('archived policy',name))
        count[out]+=1;count['path_'+path]+=1;count['terms']+=m+(j if path.startswith('fallback')else 0)
        count['checks']+=len(rec);count['products']+=prod;count['divmods']+=divs
        count['losses']+=int(out!=status)
        if path.startswith('fallback'):count['restarts']+=1
        if m:count['exit_'+str(m)]+=1
        if name in ('Sharp54','Guard','Shared') and any(row[0]==54<n for row in rec):count['tighten']+=1
        results[name]=[path,m,prod,divs,identity(rec)]
    return [d['case'],d['index'],status,identity(d['words']),results]
def examine(stream,recorded=None):
    acc={};trace=hashlib.sha256();digest=hashlib.sha256();series=0;n=0;keys=set()
    for d in stream:
        need(n==d['index']and d['case']not in keys,'request')
        keys.add(d['case']);n+=1
        digest.update(canonical(d)+b'\n')
        trace.update(canonical(evaluate(d,acc))+b'\n')
        series+=int(d['rule']=='series')
    if recorded:
        need(n==768 and digest.hexdigest()==TRIAL,'panel')
        for name in OLD:
            x=acc[name]
            y=recorded['totals'][name]
            for k,v in y.items():
                if k=='gains':continue
                need(v==x[{'multiplies':'products','comparisons':'checks','orders':'terms'}.get(k,k)],name)
    return dict(total=n,series=series,counts=acc,input_sha256=digest.hexdigest(),decisions_sha256=trace.hexdigest())
def probes(reader):
    # Check saturation, missing nearest evidence, nondivisibility and a terminal at 40.
    out={}
    for name,coeff,near,a,target in [
            ('positive',[3],False,1,1),('negative_unproven',[-3],False,1,-1),
            ('negative_proven',[-3],True,1,-1),('zero',[],True,1,0),
            ('odd_remainder',[1],True,3,1),('short_schedule',[1],True,((1<<41)-1)//6,1)]:
        f=coeff+[0]*(13-len(coeff));k=149;m=min(168,2*(820//(6*a).bit_length()))
        truth=functools.lru_cache(None)(lambda h:direct(f,a,k,h))
        p=reader.certificate(f,a,k)
        need(p[-1]==target,'original')
        d=dict(f=f,a=a,k=k,m=m,near=near,rule='series')
        out[name]={}
        for mode in ('Sharp54','Guard','Shared','Single','Double'):
            rec,path,prod,divs,j=compute(mode,d)
            last=rec[-1]
            for i,row in enumerate(rec):
                good=verify(f,a,k,m,near,mode if row[0]!=m else 'Full',row,truth)
                need(good==(i==len(rec)-1 and row[0]!=m),'arithmetic')
            need(last[-1]==target and (last[0]<m or (a,k,*last[1:])==p),'final')
            if (target==-1 and not near)or target==0 or m==40:
                need(last[0]==m,'fallback')
            out[name][mode]=[path,last[0],len(rec),prod,divs]
    for n in (40,54,56):
        h=1<<n
        for s in (1,-1):
            need(sign(h*s,h)==0 and sign((h+1)*s,h)==s,'strict')
    return out
def boundary(reader):
    result={}
    for u in (55,56,64):
        f=confluent(u,90)
        case={}
        for label,sgn in [('positive',1),('negative',-1)]:
            h=[sgn*x for x in f]
            d=dict(f=h,a=1,k=90,m=168,near=True,rule='series')
            proof=reader.certificate(h,1,90)
            need(proof[-1]==sgn,'contact')
            truth=functools.lru_cache(None)(lambda n:direct(h,1,90,n))
            moves={}
            for name in ('Ladder','Sharp54','Guard','Shared','Single','Double'):
                rec,path,prod,divs,j=compute(name,d)
                for i,row in enumerate(rec):
                    good=verify(h,1,90,168,True,name if row[0]!=168 else 'Full',row,truth)
                    need(good==(i==len(rec)-1 and row[0]!=168),'contact proof')
                n=rec[-1][0]
                need(n==(168 if name in ('Sharp54','Single','Double')or u==64 else 56) and rec[-1][-1]==sgn,'expected contact')
                if n==168:need(proof==(1,90,*rec[-1][1:]),'fallthrough')
                moves[name]=[n,prod,divs]
            case[label]=moves
        result[str(u)]=dict(coefficients=identity(f),phi_bits=sum(map(abs,f)).bit_length(),cases=case)
    return result
def negative(d):
    f=d['f'];a=d['a'];k=d['k'];m=d['m'];near=d['near']
    truth=functools.lru_cache(None)(lambda h:direct(f,a,k,h))
    rows=compute('Sharp54',d)[0]
    need(rows and rows[-1][0]<m,'negative source')
    bad=[]
    for i,name in enumerate(('order','state','threshold','vote')):
        r=list(rows[-1]);r[i]+=1
        try:verify(f,a,k,m,near,'Sharp54',r,truth)
        except ValueError:bad.append(name)
    need(len(bad)==4,'negative controls')
    return bad
def main():
    src=original()
    data=list(reconstruct(src))
    main=examine(data,src[5])
    pairs=list(cases(src))
    pair=examine(pairs)
    for rows,study in [(data,main),(pairs,pair)]:study['profile']=profile(compute,rows)
    need(pair['total']==108 and pair['series']==108,'matched')
    blob=table(data,pairs,compute)
    target=HERE/'ledger.csv'
    if sys.argv[1:]==['--write-table']:
        with target.open('xb')as stream:stream.write(blob)
    else:need(len(sys.argv)==1,'arguments')
    need(target.read_bytes()==blob,'per-row table')
    return dict(status='PASS',table_sha256=hashlib.sha256(blob).hexdigest(),trial=main,matched=pair,controls=probes(src[0]),contacts=boundary(src[0]),rejected=negative(data[0]))
if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))
