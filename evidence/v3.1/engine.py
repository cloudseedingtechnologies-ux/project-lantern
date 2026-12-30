"""EE3.1 arithmetic. Import pinned, standalone Desktop functions in a private interpreter."""
from pathlib import Path
import csv,hashlib,runpy,sys,struct,io,json
R=Path(__file__).resolve().parent
D=R/'desktop'
sys.path.insert(0,str(D))
import branch,bill,charge_gate as gate,eager,eager_bill,eager_meter
src=runpy.run_path(str(R/'ref/inputs.py'));Q=src['Q']
methods=('Branch102','EagerReuse')
def need(x,msg):
    if not x:raise ValueError(msg)
def h(b):return hashlib.sha256(b).hexdigest()
def truth():
    t={}
    for a in csv.DictReader((R/'ref/truth.csv').read_text().splitlines()):
        u=a['raw'];i=int(a['q'])
        need(i not in t.setdefault(u,{}),'duplicate')
        t[u][i]=(a['verdict'],tuple(int(x,16) for x in a['words'].split()))
    return t
def proposal(x,f):
    # On a strict failure the candidate lies in the lowest BF16 binade.
    # Recover signed unit-grid diagnostics, using even parity on an exact half.
    a=(1<<(f-1))-1
    return tuple(((abs(t)+a+((abs(t)>>f)&1))>>f)+(32768 if t<0 else 0)for t in x)
def certificate():
    """Offline proof obligations for the 16 public increments. Never used to infer a decision."""
    s=runpy.run_path(str(R/'ref/second.py'))
    for q in range(1,17):
        x=branch._STEPS[q-1]>>176
        l,u=s['weight'](q)
        need((x<<480)<=l<=u<=((x+2)<<480),'public increment')
    need(256*(2*6561+1)*6561*(1<<18)<1<<64,'error budget')
def diagnostic(x,f,mask,pk,q,meter=None):
    op=meter.op if meter else (lambda k,*a:gate.OPS[k](*a))
    req=[];words=[]
    bias=op('Sub',op('LShift',1,op('Sub',f,1)),1)
    for i,t in enumerate(x):
        if op('BitAnd',mask,op('LShift',1,i)):words.append(0);continue
        u=op('abs',t)
        n=op('RShift',op('Add',op('Add',u,bias),op('BitAnd',op('RShift',u,f),1)),f)
        dist=op('abs',op('Sub',u,op('LShift',n,f)))
        if op('Gt',n,10) or op('GtE',op('Add',dist,2),op('Add',bias,1)):raise ArithmeticError('uncertain negative cell')
        if op('LtE',u,2):req.append(i)
        words.append(op('Add',n,32768) if op('Lt',t,0) else n)
    if req:
        if meter:meter.debit('rom')
        step=op('RShift',branch._step(op('abs',q)),176)
        rev=op('Lt',q,0)
        signed=[0]*4
        w=op('LShift',1,480)
        if isinstance(pk,list):
            table=[[0]*4]*257
            for key,t in pk:table[key]=t[1:]
            aux=b''.join(v.to_bytes(3,'little',signed=True) for row in table for v in row)
        else:aux=pk[8192:11776]
        for i in range(257):
            j=12*(256-i if rev else i)
            for lane in req:
                k=j+lane*3
                val=int.from_bytes(aux[k:k+3],'little',signed=True)
                signed[lane]=op('Add',signed[lane],op('Mult',val,w))
            w=op('RShift',op('Mult',w,step),480)
        for lane in req:
            if op('LtE',op('abs',signed[lane]),1<<64):raise ArithmeticError('uncertain zero sign')
            words[lane]=32768 if op('Lt',signed[lane],0)else 0
    return tuple(words)
def original(raw,m):
    return branch.seal(raw) if m==methods[0] else eager.seal(raw)
# Bind a local Relay adapter in an isolated copy of the original function globals.
# Capture the already-computed group sums, without a second pass or mutating any module.
import types
class Recorder:
    def _group(self,b):
        self.g=branch.relay._group(b)
        return self.g
    def __getattr__(self,k):return getattr(branch.relay,k)
def pack(raw,m):
    if m==methods[0]:return branch.seal(raw)
    target=eager.seal
    store=Recorder()
    seal=types.FunctionType(target.__code__,dict(target.__globals__,relay=store),target.__name__,target.__defaults__)
    p=seal(raw)
    side=b''.join(v.to_bytes(3,'little',signed=True) for row in store.g for v in row[1:])
    need(len(side)==3084,'sum lane')
    return p[:8192]+side+p[11276:]
def box(pk,m,q):
    if m==methods[0]:return branch._box(pk,q,m)[:3]
    i=(abs(q)-1)*512
    row=pk[i:i+512];i=256*(q>0)
    mask,mark=row[i:i+2]
    return tuple(int.from_bytes(row[j:j+63],'little',signed=True) for j in range(i+2,i+254,63)),498 if mark else 102,mask
def live(pk,m,q):
    if m==methods[1]:return box(pk,m,q),pk
    hold=[]
    def tap(*args):
        a,b=branch._decode(*args)
        hold.extend(a)
        return a,b
    v=branch._box
    f=types.FunctionType(v.__code__,dict(v.__globals__,_decode=tap))
    return f(pk,q,m)[:3],hold
def run(pk,m,q):
    (x,f,mask),carry=live(pk,m,q)
    v=branch._evaluate(x,f,mask)
    if v.outcome=='YES':return 'YES',v.words
    if v.outcome=='IMPOSSIBLE':
        try:return 'IMPOSSIBLE',diagnostic(x,f,mask,carry,q)
        except ArithmeticError:return 'HOLD',None
    return 'HOLD',None
def inputs():
    for panel,name,b,order in src['streams']():yield panel,name,h(b),b,order
def registry():
    a={(v['raw'],v['method']):v for v in csv.DictReader((D/'setup.csv').read_text().splitlines())}
    b={(v['raw'],v['method'],int(v['q'])):v for v in csv.DictReader((D/'ledger.csv').read_text().splitlines())}
    return a,b
def tariff():
    certificate();labels=truth();A,B=registry()
    for panel,name,u,raw,order in inputs():
        neg=sum(j[0]!=0 for j in branch.relay._group(raw)[:128])
        for m in methods:
            p=original(raw,m)
            aug=pack(raw,m)
            need(aug[:8192]==p[:8192] and aug[11276:]==p[11276:] and len(aug)==15872,"embedding")
            if m==methods[0]:
                a,s=bill.setup(raw,m);need(p==a,'setup mismatch')
                fee=s['credits']+neg
                cnt=s['length'];public=0
                def call(q,c):return bill.charged(p,q,m,c)
            else:
                s=eager_meter.measure(raw);fee=s['credits'];cnt=8192;public=83*s['public_reads']
                def call(q,c):return eager_bill.measure(p,q,c)
            ident=h(p)
            need(len(p)==15872 and not any(p[cnt:]),'tail')
            if panel=='demand':
                f=A[u,m];need((fee,cnt,ident)==(int(f['setup']),int(f['bytes_used']),f['tree']),'setup receipt')
            for q in order:
                g=call(q,24576)
                need(g['denied'] is None and g['credits']==sum(v*gate.PRICE[k] for k,v in g['units'].items()),'fee')
                x,f,mask=g['box']
                need((x,f,mask)==box(p,m,q),'box')
                r=run(aug,m,q)
                need(r==labels[u][q],(name,m,q,r,labels[u][q]))
                need(g['outcome']==r[0]and g['words']==(r[1]if r[0]=='YES'else ()),'meter')
                if panel=='demand':
                    t=B[u,m,q]
                    need(g['outcome']==t['result'] and t['words']==' '.join('%04x'%a for a in g['words'])and
                         g['credits']==int(t['credits'])and g['pages']==int(t['pages'])and g['rom_bytes']==int(t['rom_bytes'])and
                         g['stage']==t['stage']and g['route']==t['route'],'call receipt')
                extra=gate.Meter(24576)
                if r[0]=='IMPOSSIBLE':need(diagnostic(x,f,mask,live(aug,m,q)[1],q,extra)==r[1],'signed diagnostic')
                c=g['credits']
                if q==order[0]:
                    need(call(q,c)==g,'exact cap')
                    for cap in [0,c-1]:
                        a=call(q,cap)
                        need(a['denied']and a['outcome']=='HOLD'and not a['words'] and a['credits']<=cap,'denial')
                yield dict(panel=panel,name=name,raw=u,method=m,q=q,setup=fee,index_fee=neg if m==methods[0] else 0,
                    summary=cnt,setup_rom=public,**{k:s.get(k,0)for k in ('prefix','ordinary','marked','midpoint','signed')},
                    extra_pages=(7 if m==methods[1] else 0)*extra.units['rom'],extra_rom=83*extra.units['rom'],old_bad=int(r[0]=='IMPOSSIBLE' and proposal(x,f)!=r[1]),
                    credits=c,extra=extra.credits,total=c+extra.credits,div=g['units']['FloorDiv'],wide=g['units']['wide']+extra.units['wide'],
                    pages=g['pages'],rom_bytes=g['rom_bytes'],attempts=g['attempts'],stage=g['stage'],route=g['route'],
                    peak_mul=max(g['peak_multiplier'],extra.mul_width),peak=max(g['peak_result'],extra.width),result=r[0],
                    aux_packet=h(aug),packet=ident,**{'op_'+k:g['units'][k]+extra.units[k] for k in gate.PRICE})
def data():
    b=io.StringIO()
    for i,r in enumerate(tariff()):
        if i==0:
            w=csv.DictWriter(b,r.keys(),lineterminator='\n');w.writeheader()
        w.writerow(r)
    need(i+1==6144,'ledger')
    return b.getvalue().encode()
if __name__=='__main__':sys.stdout.buffer.write(data())
