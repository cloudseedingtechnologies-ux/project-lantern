"""Independent bounds and charge checks. Run from a verified Demand release, CPython -IBS."""
import ast
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
from math import factorial
from operator import add, sub, mul, lshift, rshift, floordiv, neg, and_, gt, ge, lt, le, eq, ne
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
D = HERE.parent/'demand6'
def need(test, *note):
    if not test: raise ArithmeticError(note)

need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,
     "Run python3 -IBS")
lock = (D/'lock.json').read_bytes()
need(sha256(lock).hexdigest() == '791d08eee5c5c693ee1ae68364179229b7db9d4b77b298030bace425b96d3a12', 'source lock')
pins = json.loads(lock)['files']
for p in [D/v for v in ('bill.py','branch.py','choice.py','charge_gate.py')] + list((D/'kit').glob('*.py')):
    need(sha256(p.read_bytes()).hexdigest() == pins[str(p.relative_to(D.parent))], 'source', p)
sys.path[:0]=[str(D), str(D/'kit')]
import branch, bill, choice, arithmetic, kernels, charge_gate

def bounds():
    # Arithmetic certificates. See README.md for the inequalities.
    exp4 = sum(F(4**j, factorial(j)) for j in range(21)) + 2*F(4**21, factorial(21))
    need(exp4 < 55 and exp4**2 < 4096, 'exponents')
    err250 = F(64<<134, (1<<250)-64)
    err656 = F(512<<134, (1<<656)-512)
    need(16 + err250 + err656 + F(1,1<<498) < 17, 'mark transfers')
    U = 1<<498
    Dmax = (1<<679)-1
    nmax = 17*Dmax//(1<<126)
    rmax = 17<<186
    need(nmax.bit_length() <= 558 and (nmax<<312).bit_length() <= 870
         and rmax.bit_length() == 191 and (Dmax<<312).bit_length() == 991, 'ratio widths')
    need((171*U).bit_length() == 506 and (4*(171*U)**2).bit_length() == 1013, 'gate widths')
    need((99*17*U).bit_length() <= 511 and (100*17*U).bit_length() <= 511, 'fallback')
    need((10).bit_length() + (170*U).bit_length() <= 511
         and (99).bit_length() + (17*U).bit_length() <= 511, 'ordinary price')
    base = 30720 + 257
    setup_line = base + 24*257 + 24
    setup_branch = setup_line + 257+128+254+2*254
    setup_safe = max(setup_line+1,setup_line-2+2,base+24*35+24+(35*2+254+2*(126+35))+2)
    start = 1+1+1+4
    low = 3+1+10 + 254*(4+3) + 257*(1+5*3)
    mark = 4+3+2+3
    high = 6 + 256*(4*4+7*3) + 257*(5*6) + 5*4
    common = start + low + mark + high
    ratio = 6 + 4*(3+10+4+3+4+3+3+1+3+10+1)
    contact = 9+(3+2+4+3+5)+1+5+3+4+23+9+3+4
    sign = 5+4+12+3
    refine = 4*(contact+sign)+8
    short_m = 10+4*24
    short_o = 13+4*20
    long_pos = 5+4*46
    long_neg = 5+4*22
    signed = 4*3
    gate = short_m + long_pos + max(signed,long_neg)
    legacy = common + max(226,4*(112+48)+8) + gate+signed
    safe = common + max(ratio,refine) + gate
    strong = common + max(ratio+gate, refine+short_o+signed)
    need((setup_line,setup_branch,setup_safe) == (37169,38316,37170),'seal')
    need((common,ratio,contact,sign,refine,gate)==(23131,186,78,24,416,388),'subtotals')
    need((legacy,safe,strong)==(24179,23935,23705),'envelopes')
    query = 4096+257*16+254*3+258*35+(257+128)*35+257*(43+41)+83+64*128
    seal = 2*15872+257*(16+14)+254*3+2*129+64*128
    need((query,seal)==(61338,48666) and 128+20480+15872+69649+65536==171665,'memory')
    return dict(setup=dict(Line102=setup_line,Branch102=setup_branch,Safe102=setup_safe),
                address=start,low=low,mark=mark,walk=high,common=common,
                ratio=ratio,refine=refine,marked_gate=gate,ordinary_gate=short_o+signed,
                proposed=legacy,also_ordinary_fallback=safe,physical=strong,spare=24576-strong,
                logical_query_scratch=query,logical_seal_scratch=seal,
                largest_multiplier=506,largest_result=1013)

# Source-level numerical observer independent of the producer's AST and ordered gate.
# Interpret primitive arithmetical expressions including the negated _schedule index.
# The actual full-budget query gates are kernels.py and arithmetic.py, not charge_gate.py.
OPS = dict(Add=add,Sub=sub,USub=neg,Mult=mul,LShift=lshift,RShift=rshift,FloorDiv=floordiv,
           BitAnd=and_,abs=abs,max=max,bit_length=int.bit_length,
           Eq=eq,NotEq=ne,Gt=gt,GtE=ge,Lt=lt,LtE=le)
COST = dict(Add=1,Sub=1,USub=1,Mult=2,LShift=1,RShift=1,FloorDiv=8,BitAnd=1,abs=1,
            max=1,bit_length=1,Compare=1,rom=4,wide=2)
class Observe:
    def __init__(self):
        self.count = Counter()
        self.mul = self.bits = 0
    def price(self):
        return sum(n*COST[k] for k,n in self.count.items())
    def op(self,k,*a):
        if k=='rom':
            self.count[k]+=1
            return branch._step(*a)
        n = [abs(v).bit_length() for v in a]
        self.count[k if k in COST else 'Compare']+=len(a)-1 if k=='max' else 1
        if k=='Mult':
            self.mul = max(self.mul,max(n))
            need(self.mul<=511,'multiplier',a)
        if max(n)>511 or k=='Mult' and sum(n)>511:
            self.count['wide']+=1
        v=OPS[k](*a)
        self.bits=max(self.bits,abs(v).bit_length())
        need(self.bits<=1023,'result',v)
        return v

def opcode(name,*args):
    return ast.Call(ast.Name('_obs',ast.Load()),[ast.Constant(name),*args],[])
class ObserveSyntax(ast.NodeTransformer):
    def visit_Subscript(self,t):
        # Charge the negated key conservatively. Literal offsets are structural.
        if isinstance(t.slice,ast.UnaryOp) and isinstance(t.slice.operand,ast.Name):
            t.slice=self.visit(t.slice)
        return t
    def visit_Compare(self,t):
        need(len(t.ops)==1,'comparison')
        if isinstance(t.ops[0],(ast.Is,ast.IsNot)): return t
        return opcode(type(t.ops[0]).__name__,self.visit(t.left),self.visit(t.comparators[0]))
    def visit_BinOp(self,t):
        return opcode(type(t.op).__name__,self.visit(t.left),self.visit(t.right))
    def visit_UnaryOp(self,t):
        if isinstance(t.operand,ast.Constant):return t
        return opcode(type(t.op).__name__,self.visit(t.operand))
    def visit_AugAssign(self,t):
        raise ArithmeticError(ast.dump(t))
    def visit_Call(self,t):
        if isinstance(t.func,ast.Name):
            name=t.func.id
            if name in ('abs','max','_step'):
                return opcode('rom' if name=='_step' else name,*map(self.visit,t.args))
            need(name in ('zip','tuple','all','enumerate','range','_banks','_positions',
                          '_empty','_contact','_high'),name)
        else:
            name=t.func.attr
            if name=='bit_length':
                return opcode(name,self.visit(t.func.value))
            need(name in ('append','reverse'),name)
        return self.generic_visit(t)

def build():
    body = []
    for module,names in [
            (branch,'_used _masks _schedule _low _high _precise _contact _refine _address _mark _allzero'),
            (kernels,'ordinary factor'),
            (arithmetic,'positive negative')]:
        tree = ast.parse(Path(module.__file__).read_bytes())
        target = set(names.split())
        for t in tree.body:
            if isinstance(t,ast.FunctionDef) and t.name in target:
                target.remove(t.name)
                body.append(ObserveSyntax().visit(t))
        need(not target,'missing function',target)
    tree = ast.fix_missing_locations(ast.Module(body,[]))
    return compile(tree,'<independent bounded arithmetic>','exec')

def observe():
    rec=Observe()
    env = vars(branch).copy()
    env['_obs']=rec.op
    exec(CODE,env)
    return env,rec

def gate(env,m,X,F,mask):
    start=m.price()
    verdict,w,_=env['factor' if F==498 else 'ordinary'](X,mask)
    short=m.price()-start
    need(short<=(106 if F==498 else 93),'short gate')
    yes=no=0
    if verdict=='MORE':
        w,accept,terms=env['positive'](X,F,2,mask)
        yes=m.price()-start-short
        if accept:verdict='YES'
        else:
            verdict='IMPOSSIBLE' if env['negative'](terms,F,2) else 'HOLD'
            no=m.price()-start-short-yes
        need(yes<=189 and no<=93,'long gate')
    if verdict!='YES':w=()
    else:w=tuple(m.op('Add',t,32768) if m.op('Eq',t,0) and m.op('Lt',z,0) else t
                 for t,z in zip(w,X,strict=True))
    need(m.price()-start<=388,'whole gate')
    return verdict,w,dict(short=short,positive=yes,negative=no,signed=m.price()-start-short-yes-no)

def pack(entries):
    # entries in increasing key order for the observer controls
    raw=bytearray()
    for k,rows in entries:
        for r in rows:raw.extend(struct.pack('<5h',k,*r))
    need(len(raw)==20480,'raw')
    return bytes(raw)

def panel():
    # Seed-independent analytic controls. No prior or challenge stream is read.
    keys=range(-128,129)
    def simple(lev):
        return pack((k,[lev(k)]*(1+(1791 if k==0 else 0)))for k in keys)
    yield 'masked',simple(lambda k:(0,0,0,0))
    yield 'dense',simple(lambda k:(-128,128,k,-k))
    for n in (36,37,256):
        t=tight_keys(n) if n<=128 else [k for k in keys if k]
        yield 'threshold'+str(n),pack((k,[(1,1,1,1)]*(1+(2048-n if i==0 else 0)))for i,k in enumerate(t))
    yield 'one',pack([(127,[(-128,128,-128,128)]*2048)])
    def shifts(strides):
        a=[1]
        for t in strides:
            a=[x-y for x,y in zip([0]*t+a,a+[0]*t)]
        return [0]*((257-len(a))//2)+a+[0]*((258-len(a))//2)
    high=[1+j%10 for j in range(34)]
    for name,strides in [('mark',[1]*13),('mark2',[1]*13),('contact',high),('below',high),('above',high)]:
        s=shifts(strides)
        if name.startswith("mark"):s=[x*(4 if name=="mark" else 2) for x in s]
        counts=[4*max(1,(abs(v)+251)//252) for v in s]
        counts[128]+=2048-sum(counts)
        need(min(counts)>0,'construction')
        blocks=[]
        for k,n,total in zip(keys,counts,s,strict=True):
            rows=[]
            for i in range(n):
                v=max(-63,min(63,total))
                total-=v
                c=0 if name.startswith('mark') else 64+(i%4==0)
                if name=='above':rows.append((-c-v,)*4)
                elif name=='below':rows.append((-c+v,)*4)
                else:rows.append((c+v,-c-v,v,-v))
            need(total==0,'coefficient')
            blocks.append((k,rows))
        yield name,pack(blocks)

def tight_keys(j):
    # Occupied magnitudes 67,71,...,127 generate the entire layer 33..64.
    def side(n):
        lead=list(range(67,128,4))
        return (lead+[k for k in range(65,129)if k not in lead])[:n]
    b=min(64,j-16)
    return sorted([-x for x in side(b)]+side(j-b))

def schedule_bounds():
    # All J >=32 permit realizations attaining the relevant worst-case bound.
    def limit(H):
        return (896*H-492)//(7*H+4) if H<=2 else (896*H-572)//(7*H+3)
    def net(keys,H):
        entries=[(k,None) for k in keys]
        c=sum(len(z) for z in branch._schedule(entries))
        j=len(keys)
        b=sum(k<0 for k in keys)
        need(c==126+j and b==min(64,j-16),'tight',len(keys),b,c)
        return 7*H*(254-c)-(j+b+254+2*c)-2
    records=[]
    for H in range(1,33):
        j=limit(H)
        frozen=(896*H-508)//(7*H+4)
        n0=net(tight_keys(j),H)
        n1=net(tight_keys(j+1),H)
        need(32<=frozen<=j<=127 and n0>=0>n1,'threshold',H)
        need(choice.select(0,frozen,H)==('Branch102',2)
             and choice.select(0,frozen+1,H)==('Line102',2),'frozen')
        records.append(dict(horizon=H,frozen=frozen,sharp=j,worst_net=n0,next_net=n1))
    return records

def full_gate_tests():
    results=[]
    U=1<<498
    for i in range(1,34,2):
        for mask in (0,1,5,15):
            X=[0 if mask>>j&1 else -(i*U//2)for j in range(4)]
            e,m=observe()
            verdict,w,parts=gate(e,m,X,498,mask)
            bc=charge_gate.gate(X,498,mask)
            need((verdict,w)==(bc['outcome'],bc['words']),'box gate')
            # Deliberately invoke either proof even if the short test was final.
            start=m.price()
            _,accept,terms=e['positive'](X,498,2,mask)
            pos=m.price()-start
            start=m.price()
            reject=e['negative'](terms,498,2)
            neg_fee=m.price()-start
            need(pos<=189 and neg_fee<=93 and not(accept and reject and mask!=15),'abstract')
            results.append((parts['short'],pos,neg_fee))
    maxima=[max(t[i]for t in results) for i in range(3)]
    need(maxima==[106,189,93],'gate controls',maxima)
    fall=Counter()
    for k in range(1,5):
        for off in range(-8,9):
            msk=15 ^ ((1<<k)-1)
            x=(10*U)//11+off
            X=[-x]*k+[0]*(4-k)
            e,m=observe()
            verdict,w,parts=gate(e,m,X,498,msk)
            bc=charge_gate.gate(X,498,msk)
            need((verdict,w)==(bc['outcome'],bc['words']) and
                 m.price()-parts['signed']==bc['credits'],'contact gate')
            if parts['positive']:fall[verdict]+=1
            else:fall['short']+=1
    need(set(fall)>={'YES','IMPOSSIBLE','HOLD'}, 'fallback outcomes')
    return dict(count=len(results),independent_phase_maxima=maxima,transition=dict(fall))

def bound_pair():
    low=F(512-88,512)/(128*2048*F(4,3))
    high=F(512,512-88)/(128*2048*F(3,4))
    for j in range(34):
        d=1+j%10
        low*=F(d,512+d)
        high*=F(d,512-d)
    need(F(1,1<<256) < low < high < F(1,1<<252),'midpoint separation')
    def fold(a,j):
        return [x-y for x,y in zip([0]*j+a,a+[0]*j)]
    prod=[1]
    for j in range(34):prod=fold(prod,1+j%10)
    need(len(prod)==176,'degree')
    prob={k:v for k,v in panel() if k in ('above','below')}
    seen={}
    for k,sign in [('above',-1),('below',1)]:
        a=[0]*257
        for i,x,y,z,w in struct.iter_unpack('<5h',prob[k]):
            need(x==y==z==w,'equal lanes')
            a[i+128]+=4*x+257
        need(a==[0]*40+[sign*4*v for v in prod]+[0]*41,'signal polynomial')
        seen[k]=dict(low=str(low),high=str(high),degrees=[-88,87])
    return seen

def check():
    summary=bounds()
    audit={}
    for desc,raw in panel():
        item=dict(raw=sha256(raw).hexdigest(),methods={})
        for method in ('Line102','Branch102'):
            pk,setup=bill.setup(raw,method)
            g=branch.relay._group(raw)
            e,m=observe()
            entries=e['_used'](g)
            mask,prop=e['_masks'](entries)
            plans=e['_schedule'](entries) if method=='Branch102' else ([],[])
            b=sum(k<0 for k,_ in entries) if method=='Branch102' else 0
            need(m.price()+30720==setup['credits']+b,'setup charge',desc)
            need(branch._encode(entries,mask,prop,plans)==pk,'packet')
            st=m.price()+30720
            need(st<=summary['setup'][method] and setup['pages']<=(8 if method=='Branch102' else 7),'seal')
            if desc=='masked':need(st==summary['setup'][method],'sharp seal')
            critical=[]
            stages=Counter()
            hits=[]
            for q in range(-16,17):
                if q==0:continue
                target=bill.charged(pk,q,method)
                e,m=observe()
                allzero=e['_allzero'](mask)
                if allzero:
                    centers,F=(0,0,0,0),102
                    pages=1
                    visited=False
                else:
                    pages=setup['pages']
                    inc,sign=e['_address'](q)
                    feed=[(k+128,row) for k,row in entries]
                    d,n=e['_low'](inc,sign,method=='Branch102',plans,feed)
                    mark=e['_mark'](d,n)
                    need(m.price()<=5923,'low')
                    high=e['_high']
                    fees=[]
                    def counted(*args):
                        t=m.price()
                        v=high(*args)
                        fees.append(m.price()-t)
                        return v
                    e['_high']=counted
                    t=m.price()
                    if mark:
                        F=498
                        centers=e['_precise'](counted(inc,sign,feed))
                        visited=True
                    else:
                        F=102
                        centers,visited=e['_refine'](d,n,inc,sign,feed,mask,prop)
                    need(len(fees)==visited and sum(fees)<=summary['walk'],'high walk')
                    extra=m.price()-t-sum(fees)
                    need(extra<=summary['ratio' if mark else 'refine'],'correction')
                pre=m.price()
                verdict,w,parts=gate(e,m,centers,F,mask)
                if F==102:need(parts['positive']==0,'ordinary fallback')
                need((centers,F,mask)==target['box'] and verdict==target['outcome'] and
                     w==target['words'] and pages==target['pages'] and target['pre']==pre,'result',desc,q)
                need(m.count==Counter(target['units']) and m.price()==target['credits']<=summary['physical'],
                     'charge',desc,q,m.count,target['units'])
                need((m.mul,m.bits)==(target['peak_multiplier'],target['peak_result']) and m.mul<=506
                     and m.bits<=1013,'width')
                if desc in ('above','below') and abs(q)==1:
                    expected=0xbf01 if desc=='above' else 0xbf00
                    need(verdict=='YES' and tuple(w)==(expected,)*4 and target['stage']=='refined','threshold side')
                    fee=m.price()
                    need(bill.charged(pk,q,method,fee)==target and fee==23550,'exact cap')
                    for cap in [0,fee-1]:
                        v=bill.charged(pk,q,method,cap)
                        need(v['denied'] and not v['words'] and v['outcome']=='HOLD' and v['credits']<=cap,'denial')
                    critical.append(dict(q=q,price=fee,word=f'{expected:04x}',paid=pre,denied=[0,fee-1]))
                stages[target['stage']]+=1
                hits.append((m.price(),q,m.mul,m.bits))
            item['methods'][method]=dict(setup=st,stages=dict(stages),critical=critical,peak=max(hits)[0],
                                         peak_q=max(hits)[1],mul=max(z[2]for z in hits),
                                         bits=max(z[3]for z in hits),address_count=len(hits))
        audit[desc]=item
    for label,route in [('contact','refined'),('mark','marked')]:
        need(audit[label]['methods']['Line102']['stages'].get(route,0)>0,'missing route',label)
    return dict(status='PASS',source=sha256(lock).hexdigest(),bounds=summary,
                tight=schedule_bounds(),abstract=full_gate_tests(),controls=audit,midpoint=bound_pair())

if __name__=='__main__':
    CODE=build()
    print(json.dumps(check(),sort_keys=True,indent=2))
