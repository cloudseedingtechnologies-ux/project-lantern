"""Independent seal accounting from an already charged StrandGrid summary."""
from pathlib import Path
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json, struct, sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
if ROOT.name=='duet_audit' and HERE.name=='deliver' and not (ROOT/'duet8').is_dir():
    ROOT=ROOT.parent
sys.path[:0]=[str(ROOT/'duet8'),str(ROOT/'eager6'),str(ROOT/'demand6/oracle')]
import duet, fees, count, reader, eager, physical

def need(ok,label):
    if not ok:raise ValueError(label)

def digest(x):return sha256(x).hexdigest()

def material(d):
    b=bytearray()
    for k,(n,*v)in sorted(d.items()):
        need(-128<=k<=128 and n>0 and len(v)==4 and max(map(abs,v))<=128*n,'capacity')
        for j in range(n):
            a=[min(128,max(0,abs(x)-128*j))*(-1 if x<0 else 1)for x in v]
            b.extend(struct.pack('<5h',k,*a))
    need(len(b)==20480,'input length')
    return bytes(b)

def fixtures():
    yield 'zero',{0:(2048,0,0,0,0)}
    yield 'only-center',{0:(2048,262144,-262144,1,-1)}
    yield 'one-side',{128:(2048,262144,-262144,1,-1)}
    yield 'paired-limit',{-128:(1024,-131072,131072,131072,-131072),128:(1024,131072,-131072,131072,-131072)}
    yield 'linked',{k:(n,n,-2*n,3*n,-4*n) for k,n in
                    [(j,7) for j in range(-128,128)]+[(128,256)]}
    yield 'unsigned-pairs',{k:(8,3*abs(k),k,(k+1)**2%257,k%3-1)
                              for k in range(-128,129)if k}
    yield 'tie-price',{-1:(1,0,0,0,0),1:(1,0,0,0,1),2:(2046,0,0,0,0)}
    yield 'prepare-reversal',{-1:(1,0,0,0,1),1:(1,0,1,1,1),2:(2046,0,1,1,0)}
    yield 'choice-reversal',{-1:(1,0,0,0,1),1:(2047,0,0,0,0)}
    yield 'choice-win',{-1:(1,0,0,0,1),1:(2047,0,0,0,1)}
    yield 'constant-ties',{j:(8,514,-514,518,-518) for j in range(-128,128)}
    for sign in (-1,1):
        for t in (1,4):
            p=[1]
            for d in [1]*12+[t]:
                p=[a-b for a,b in zip([0]*d+p,p+[0]*d)]
            x={sign*(128-i):[max(1,(abs(v)+31)//32),-3*v,2*v,-v,4*v]for i,v in enumerate(p)}
            x[sign*128][0]+=2048-sum(y[0]for y in x.values())
            yield 'small%d_%d'%(sign,t),x
            if t==1:
                x={sign*(128-i):[max(1,(abs(v)+127)//128),v,0,0,0]for i,v in enumerate(p)}
                x[-sign*128]=[2048-sum(y[0]for y in x.values()),0,0,0,0]
                yield 'one-mark%d'%sign,x
    p=[1]
    for j in range(34):
        d=j%10+1
        p=[a-b for a,b in zip([0]*d+p,p+[0]*d)]
    x={}
    for i,v in enumerate(p):
        m=max(1,(abs(v)+251)//252)
        x[i-47]=[4*m,m*257+v,-257*m-v,257*m-v,v-257*m]
    gap=2048-sum(r[0]for r in x.values())
    x[-47]=[a+b*(gap//4)for a,b in zip(x[-47],[4,257,-257,257,-257])]
    yield 'beyond-midpoint',x
    y={k:(n,a-257*(n//4),b+257*(n//4),-n,n)for k,(n,a,b,c,d) in x.items()}
    yield 'signed-zeros',y

@lru_cache(None)
def point(k,bits):
    a,b=physical.exponential(k)
    need(a>>(physical.WIDTH-bits)==b>>(physical.WIDTH-bits),'exponential')
    return a>>(physical.WIDTH-bits)

@lru_cache(None)
def high_table(j):
    inc=point(j,656)
    vals=[1<<656]
    for _ in range(256):
        vals.append((vals[-1]*inc)>>656)
    return vals

def stats(data):
    items=sorted(data.items())
    large=[r for k,r in items if k==128 or r[0]>=256]
    regular=[r for k,r in items if k!=128 and r[0]<256]
    mags=sorted(set(abs(k)for k in data if k))
    M=len(mags)
    direct=[]
    T=rep=links=0
    for lane in range(5):
        rows=[r for r in regular if r[lane]]
        if len(rows)>=8 and any(len(rows)==n and rows[0][i] and all(
            r[i]*rows[0][lane]==r[lane]*rows[0][i] for k,r in items) for i,n in direct):
            T+=10
            links+=1
        else:
            direct.append((lane,len(rows)))
            c=Counter(r[lane]for r in rows)
            T+=len(rows)+2*len(c)+3*len(large)
            rep+=sum(t>1 for t in c.values())
    ar=groups=0
    for sign in (-1,1):
        for lane in range(5):
            p=[data.get(k,[0]*5)[lane]+sign*data.get(-k,[0]*5)[lane] for k in mags]
            c=Counter(x for x in p if x)
            groups+=len(c)
            ar+=sum(c.values())
            rep+=sum(t>1 for t in c.values())
    closure=set(mags)
    for k in reversed(range(2,129)):
        if k in closure:closure.update([k//2,(k+1)//2])
    common=20*M+5+ar+groups
    return dict(M=M,T=T,A=len(closure-{1}),links=links,choice=56+2*rep,prepare=common,
                extra_radix=3*ar,pair_dot=2*M+25+ar+2*groups)

def size(x):return 1+2*int(x.bit_length()>511)
def product(x,y):return 2+2*int(x.bit_length()+y.bit_length()>511)

def crucial(high):
    # Count exact two-stage signed division while independently computing the result.
    D=high[0]
    h,l=divmod(D,1<<328)
    fee=6
    out=[]
    for n in high[1:]:
        r,rem=divmod(n<<312,D)
        fee+=size(n)+10+product(r,h)+size(r*h)+product(r,l)+size(r*h<<328)
        fee+=max(size(n<<312),size(r*D))+size(r)+size(rem)+10+max(size(r<<312),size((rem<<312)//D))
        out.append((n<<624)//D)
    return tuple(out),fee

def phase(data,q,mask,prop):
    values=[sum(r[i]*point(k*q,250)for k,r in data.items())for i in range(5)]
    D=values[0]
    N=values[1:]
    peak=max(map(abs,N))
    hit=D<=peak<<128
    mark=hit and (peak<<126)<(D<<4)
    extras=9+3*hit
    hi=None
    def upper():
        nonlocal hi
        if hi is None:
            p=high_table(abs(q))
            hi=[sum(r[i]*p[128+(k if q>0 else -k)]for k,r in data.items())for i in range(5)]
        return hi
    if mark:
        out,count=crucial(upper())
        extras+=count
    else:
        out=[]
        for j,n in enumerate(N):
            x=(n<<228)//D
            a=abs(x)
            t=(a+(1<<100))>>101
            extras+=14+int(t>0)
            valid=0<t<1<<134
            if valid:extras+=4
            valid=valid and abs(a-t*(1<<101))<=1
            if valid:
                extras+=8
                p=max(0,t.bit_length()-9)
                if t%(2<<p)==1<<p:
                    g=(abs(n)<<127)-t*D
                    extras+=8
                    if abs(g)>D>>109:
                        extras+=3
                        move=1 if g>0 else -1
                    else:
                        extras+=1+3*int(g==0)
                        if g==0 and prop>>j&1:
                            move=0
                        else:
                            den=upper()[0]
                            num=hi[j+1]
                            diff=(abs(num)<<127)-t*den
                            extras+=17+2*size(num)+3+2*size(diff)
                            if abs(diff)<=den>>512:
                                out.append(x)
                                continue
                            extras+=size(diff)
                            move=1 if diff>0 else -1
                    extras+=3+int(n<0)
                    x=((t<<101)+move)*(-1 if n<0 else 1)
            out.append(x)
        extras+=8
        if max(map(abs,out))>=15<<102:
            for j,x in enumerate(out):
                extras+=3
                if mask>>j&1:continue
                extras+=2
                if abs(x)>1:continue
                y=N[j]
                extras+=4
                if (abs(y)<<126)<=D>>110:
                    y=upper()[j+1]
                    extras+=2*size(y)+3+size(y<<126)
                    if (abs(y)<<126)<=hi[0]>>513:continue
                extras+=size(y)
                out[j]=1 if y>0 else -1
    if hi is not None:
        # Low halves summed with signed coefficients may have either sign.
        p=high_table(abs(q))
        for i in range(5):
            highsum=sum(r[i]*(p[128+(k if q>0 else -k)]>>328)for k,r in data.items())
            extras+=1+size(highsum<<328)
    return tuple(out),extras,'marked' if mark else 'refined' if hi is not None else 'ordinary'

def trial(name,d,session):
    raw=material(d)
    _,invoice=count.setup(raw,reader.TABLE)
    s=stats(d)
    M,T,A=s['M'],s['T'],s['A']
    need((M,T,s['links'])==(invoice['magnitude'],invoice['dot'],invoice['link_count']),'coefficient forms')
    mask,prop=invoice['mask'],invoice['prop']
    active=mask!=15
    goal=eager.seal(raw)
    ref={}
    truth={}
    ties=negative_zero=0
    g=physical.group(raw)
    need(g[0]=={k:list(r)for k,r in d.items()},'unpacking')
    need(mask==sum(1<<(i-1)for i,x in g[1].items()if x==0) and
         prop==sum(1<<(i-1)for i in g[1]),'masks')
    for j in range(1,17):
        for q in (-j,j):
            x,c,stage=phase(d,q,mask,prop)if active else ((0,0,0,0),0,'mask')
            off=(j-1)*512+256*(q>0)
            block=bytes([mask,int(stage=='marked')])+b''.join(a.to_bytes(63,'little',signed=True)for a in x)+bytes(2)
            need(goal[off:off+256]==block,'reference '+str((name,q)))
            ref[q]=(c,stage)
            bounds=physical.intervals(*g,q)
            w,t=physical.nearest(bounds)
            verdict,_=physical.decision(bounds,w)
            truth[q]=(verdict,tuple(w) if verdict=='YES' else ())
            ties+=t
            negative_zero+=truth[q][1].count(32768)
            shift=physical.F-(498 if stage=='marked'else 102)
            need(all((v-2)<<shift<=lo<=hi<=(v+2)<<shift for v,(lo,hi) in zip(x,bounds)),'radius')
    need(not any(goal[8192:]),'padding')
    results={}
    common={}
    details={}
    for method in duet.NAMES:
        local=method=='DuetLocal'
        solo=method=='Solo'
        parity=method in ('Choose','Parity')
        choose=method=='Choose'
        used=active and (method=='Parity' or choose and s['pair_dot'] < 2*T)
        packet,b=fees.setup(raw,method,None if local else session.public)
        client=duet.Client(raw,method,None if local else session,packet)
        need(packet==goal==client.packet,'packet contents')
        value=1
        generation={}
        high={}
        stages={}
        if active:
            value+=int(parity)*s['prepare']+int(choose)*s['choice']+int(local)*(M+254+2*A)
            for j in range(1,17):
                built=0
                value+=21+14*A+2*M if local else (14+4*M)*(1+solo)+2*solo
                value+=s['pair_dot'] if used else 2*T
                for q in (-j,j):
                    c,stage=ref[q]
                    stages[str(q)]=stage
                    value+=c
                    if stage=='ordinary':continue
                    end=max(1,128+max(k if q>0 else -k for k in d))
                    if solo:built=0
                    actual=max(built,end)
                    value+=2*T+3+6*int(not built)+37*(actual-max(1,built))
                    built=actual
                    generation[str(q if solo else j)]=actual
                    high[str(q)]=actual
        need((generation,high,stages)==(b['generation'],b['high'],b['stages']),'high reuse')
        need(b['core']==value and b['setup']==value+invoice['setup'],'cost '+str((name,method,value,b['core'],b['core']-value)))
        need(b['steps_built']==sum(k-1 for k in generation.values()) and b['walks']==len(generation),'steps')
        need(b['parity']==int(used) and b['radix']==invoice['radix']+s['extra_radix']*int(active and parity),'group select')
        required={q:max(1,128+max(k if int(q)>0 else -k for k in d))for q in high}
        loads=[(32 if solo else 16)*int(active),0,0]
        if not local:loads[1:]=[2*loads[0],M*loads[0]]
        traffic=sum(a*w for a,w in zip(loads,(83,80,64)))
        need(b['needed']==required and b['loads']==loads and b['public_read']==traffic,'table')
        need(b['init']==(1316 if local else 16616)and b['public']==(1328 if local else 65072),'init')
        need(b['mult']<=511 and b['peak']<=1023 and b['steps']==A*(active and local),'limits')
        need(b['two_dot']==2*T and b['pair_dot']==s['pair_dot']*(parity and active),'dot totals')
        for q,answer in truth.items():
            v=client.ask(q)
            p=client.paid(q)
            need((v.outcome,v.words)==answer and (p['outcome'],p['words'])==answer and
                 p['route']==v.route and p['pages']==1 and not p['rom_bytes'],'verdict '+str((name,method,q,answer,v)))
            if q not in common:common[q]=p
            need(common[q]==p,'online invariance')
            c=p['credits']
            need(0<c<=24576 and client.paid(q,c)==p,'exact cap')
            for cap in (0,c-1):
                r=client.paid(q,cap)
                need(r['outcome']=='HOLD' and r['route']=='budget'and not r['words']
                     and r['denied'] and r['credits']<=cap,'short budget')
        results[method]=value
        details[method]=dict(traffic=traffic,peak=b['peak'],mult=b['mult'],radix=b['radix'],walks=b['walks'],steps=b['steps_built'])
    if active:
        saving=2*T-s['pair_dot']
        du=results['Duet']
        both=sum(6+37*(min(required[str(j)],required[str(-j)])-1)
                 for j in range(1,17)if str(j)in required and str(-j)in required)
        need(results['Solo']-du==16*(16+4*M)+both,'shared savings')
        need(results['DuetLocal']-du==366+226*A-31*M,'local crossover')
        need(results['Parity']-du==s['prepare']-16*saving,'fixed parity delta')
        need(results['Choose']-du==s['prepare']+s['choice']-16*max(0,saving),'choice delta')
    else:need(set(results.values())=={1},'mask cost')
    return dict(name=name,raw=digest(raw),packet=digest(goal),base=invoice['setup'],core=results,shape=s,
                stages=dict(Counter(stage for cost,stage in ref.values())),generation=generation,needed=required,
                votes=dict(Counter(v[0]for v in truth.values())),ties=ties,negative_zero=negative_zero,details=details,
                online=sum(p['credits']for p in common.values()),selected=bool(used))

def control(session):
    def fault(blob,i):
        return blob[:i]+bytes([blob[i]^1])+blob[i+1:]
    valid=material(dict(fixtures())['prepare-reversal'])
    client=duet.Client(valid,'Duet',session)
    wrong=material(dict(fixtures())['only-center'])
    cases={
       'bad directory':lambda:duet.Session(fault(session.public,1328)),
       'bad step':lambda:duet.Session(fault(session.public,0)),
       'bad paired bytes':lambda:duet.Session(fault(session.public,65071)),
       'omitted session':lambda:duet.Client(valid),
       'extra session':lambda:duet.Client(valid,'DuetLocal',session),
       'truncated':lambda:duet.Client(valid[:-1],'Duet',session),
       'out of range':lambda:duet.Client(b"\x81\x00"+valid[2:],'Duet',session),
       'mismatched record':lambda:duet.Client(wrong,'Duet',session,client.packet),
       'invalid query':lambda:client.ask(0),
       'boolean query':lambda:client.paid(True),
       'excess cap':lambda:client.paid(-1,24577),
    }
    for i in (0,1,2,254,8191,15871):
        cases[f'packet {i}']=lambda i=i:duet.Client(valid,'Duet',session,fault(client.packet,i))
    for label,fn in cases.items():
        try:fn()
        except ValueError:continue
        raise ValueError('accepted '+label)
    return sorted(cases)

def powers(public):
    # Exercise every low weight and exact high power at every absolute tick.
    # Padding, extending, and requesting a shorter view must leave the prefix unchanged.
    magnitudes=list(range(1,129))
    plan=[(i,i//2,(i+1)//2)for i in range(2,129)]
    peak_top=peak_bottom=pair_width=0
    for j in range(1,17):
        table=high_table(j)
        pos=point(j,656)
        reuse=eager.compact.row(j,eager._STEPS[j-1])
        need(eager._STEPS[j-1]==pos,"eager step")
        hi,lo=[],[]
        for length in (0,1,2,51,25,255,256,1):
            want=max(len(hi),2,length+1)
            H,L=duet._parents(hi,lo,pos,length)
            n=len(hi)
            values=[(a<<328)+b for a,b in zip(H,L,strict=True)]
            need(values==table[:n]+[0]*(257-n) and n==want and n<=257,'prefix views')
            H.reverse()
            L.reverse()
            need(H[::-1][:n]==hi and L[::-1][:n]==lo,'reversal alias')
        peak_top=max(peak_top,max(hi).bit_length())
        peak_bottom=max(peak_bottom,max(lo).bit_length())
        for q in (-j,j):
            step,neg,loaded=duet.pg.load(public,q,magnitudes)
            local=reader._low(step,neg,(plan,plan),range(257))
            exact=[point(k*q,250)for k in range(-128,129)]
            need((reuse[::-1] if q<0 else reuse)==tuple(exact),"eager powers")
            need((step,neg)==(pos,q<0) and exact==loaded==local,'all low powers')
            pair_width=max(pair_width,max((exact[128+k]+exact[128-k]).bit_length() for k in magnitudes))
    need(peak_top<=340 and peak_bottom<=328 and pair_width<=256,'limb widths')
    return dict(signed_low_addresses=32*257,powers=16*257,top=peak_top,bottom=peak_bottom,sum_width=pair_width)

def main():
    session=duet.Session()
    rows=[trial(n,d,session)for n,d in fixtures()]
    ix={z['name']:z for z in rows}
    need(len(ix)==len(rows)==len(set(z['raw']for z in rows)),'unique synthetic input')
    need(ix["only-center"]["packet"]==ix["one-side"]["packet"],"distinct inputs with equal outputs")
    need(ix['constant-ties']['ties']==128 and ix['signed-zeros']['negative_zero'],'rare rounding')
    for nm,delta,chosen in [('prepare-reversal',117,True),('choice-reversal',41,True),('choice-win',-9,True),('tie-price',113,False)]:
        z=ix[nm]
        need(z['core']['Choose']-z['core']['Duet']==delta and z['selected']==chosen,nm)
    inputs={}
    for m in list(sys.modules.values()):
        path=getattr(m,"__file__",None)
        if not path:continue
        path=Path(path).resolve()
        if path.is_relative_to(ROOT) and path.relative_to(ROOT).parts[0] in ("duet8","strand7","fold7","eager6","demand6"):
            inputs[str(path.relative_to(ROOT))]=digest(path.read_bytes())
    audits=len(rows)*32*len(duet.NAMES)
    print(json.dumps(dict(status='PASS',sha256=inputs,checker=digest(Path(__file__).read_bytes()),
                          public=digest(session.public),power_checks=powers(session.public),control_rejections=control(session),fixtures=rows,
                          comparisons=audits,exact_budget_repeats=audits,denials=2*audits,
                          packets=len(rows)*len(duet.NAMES),independent_answers=len(rows)*32),indent=2,sort_keys=True))
if __name__=='__main__':main()
