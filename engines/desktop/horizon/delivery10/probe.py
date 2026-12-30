"""Read one bounded synthetic wire. Offline physical checks are outside the numerical budget."""
import sys,json,argparse,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/'after13').is_dir()else HERE.parent
sys.path[:0]=[str(ROOT/'after13'),str(ROOT/'orbit_prior/deliver')]
import harbor,tide,taylor
from harbor import ck,need,sha
def fmt(w):return ' '.join(format(i,'04x')for i in w)
def canon(z):return json.dumps(z,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def refcheck(raw,a,b,w):
    # Separate physical decoder checks padding, signed ticks, ties and nonzero underflow.
    need(len(raw)==20480 and not any(raw[14336:]),'wire length or pad')
    v=[]
    for i in range(2048):
        s=int.from_bytes(raw[i*7:i*7+7],'little')
        row=tuple(((s>>(9*h))&511)-128 for h in range(6))
        need(s>>54==0 and max(row)<=128,'field')
        v.append(row)
    return taylor.Original(v).check(a,b,w)
def examine(raw,a,b,H,method,bank,cap,pin=None,stress=False):
    need(type(a)is type(b)is type(H)is type(cap)is int and 1<=abs(a)+abs(b)<=16
         and 1<=H<=544 and 0<=cap<=24576,'input')
    lib={'Harbor':harbor,'Tide':tide}[method]
    r=lib.make(raw,H,bank)
    binding=lib.receipt(r)
    if pin is not None:need(canon(pin)==canon(binding),'pinned source, length, policy or packet')
    binding=pin or binding
    p=r.state.packet
    res=lib.ask(r,a,b,cap)
    w=res['words'];cost=res['credits'];decision=res['decision']
    ref=refcheck(raw,a,b,w)
    k=ref['nearest']
    need(cost<=cap and res['width']<=1023 and res['mult']<=511 and res['visits']<=15
         and res['attempts']<=10 and (decision=='YES')==bool(w),'constraints')
    need(decision=='HOLD'or (decision=='YES')==(ref['feasible']=='POSSIBLE'),'feasibility')
    need(all(x==y or res['uncertain']&(1<<i)for i,(x,y)in enumerate(zip(w,k))),'signed claim')
    item=dict(binding=binding,query=[a,b],cap=cap,decision=decision,delivered=fmt(w)or None,
              preparation=r.setup,setup_read_bytes=r.reads,query_cost=cost,
              public_start={'Shore':39159,'Ripple':33251,'Horner':91033}[r.route],
              visits=res['visits'],reads=res['visits']*512+res['public_reads'],
              signed_proof=bool(w)and not res['uncertain'],uncertain_mask=res['uncertain'],
              truth=ref['feasible'],offline_nearest=fmt(k),ties=ref['ties'],zero=ref['zeros'],
              negative_underflow=ref['negative_zero'],trace_sha256=sha(canon(res)))
    if stress:
        need(cap==24576 and cost>0 and lib.receive(raw,H,p,binding,bank)==r,'receipt')
        need(res==lib.ask(r,a,b,cost),'exact')
        cuts=[]
        for n in (cost-1,0):
            t=lib.ask(r,a,b,n)
            need(0<=t['credits']<=n and t['decision']=='HOLD'and not t['words']and t['denied'],'cutoff')
            cuts.append([n,t['credits'],t['denied']])
        item['cuts']=cuts
        record=lib.response(r,a,b,cap)
        need(lib.verify(raw,H,p,binding,a,b,cap,record,bank)==record,'reopen')
        def refused(f):
            try:f()
            except (ArithmeticError,ValueError):return True
            raise ValueError('failed to detect corruption')
        altered=dict(record,credits=cost+1)
        if w:altered.update(words=(w[0]^1,)+w[1:])
        item['detected']=sum(map(refused,[
            lambda:lib.receive(raw,H,p[:-1]+bytes([p[-1]^1]),binding,bank),
            lambda:lib.receive(raw,H,p,dict(binding,raw='f'*64),bank),
            lambda:lib.verify(raw,H,p,binding,a,b,cap,altered,bank),
            lambda:lib.verify(raw,H,p,binding,a,b,cap,dict(record,query=[-a,-b]),bank)]))
    return item
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('wire',type=Path)
    for k in ['a','b']:p.add_argument(k,type=int)
    p.add_argument('--length',type=int,required=True)
    p.add_argument('--method',choices=['Harbor','Tide'],default='Harbor')
    p.add_argument('--bank',choices=['Shore','Ripple'],default='Shore')
    p.add_argument('--cap',type=int,default=24576)
    p.add_argument('--pin',type=Path)
    t=p.parse_args()
    z=examine(t.wire.read_bytes(),t.a,t.b,t.length,t.method,t.bank,t.cap,
        json.loads(t.pin.read_bytes()) if t.pin else None)
    print(json.dumps(z,sort_keys=True,indent=2))
