"""Arithmetic stress checks against the private Desktop referee. No native code or candidate."""
import json,runpy,sys,hashlib,os,struct,math
from pathlib import Path
from decimal import Decimal,localcontext
from fractions import Fraction as F
from collections import Counter

def need(ok,text):
    if not ok:raise ValueError(text)

def main(src,out):
    need(hashlib.sha256(src.read_bytes()).hexdigest()=='0b81e848c5522ea6cbf549f16c639f4169b746a836e9dd95409de3cdb2e37fd3','version')
    fn=runpy.run_path(str(src))
    count=Counter()
    finite=[]
    for u in range(65536):
        x=struct.unpack('>f',struct.pack('>HH',u,0))[0]
        if not math.isfinite(x):
            try:fn['bf'](u)
            except ValueError:count['BF16_nonfinite_rejected']+=1
            else:raise ValueError('nonfinite BF16 accepted')
        else:
            a=fn['bf'](u)
            need(F(a,2**133)==x,'BF16 widening')
            finite.append((x,a))
    count['BF16_exact_decodes']=len(finite)
    for k in range(0,len(finite),64):
        block=finite[k:k+64]
        w=struct.pack('<64d',*(x for x,_ in block))
        got=fn['decode'](w,'BF16')
        need(all(y==a*2**941 for y,(_,a) in zip(got,block,strict=True)),'returned BF16')
        count['BF16_widened_accepted']+=64
    values=[math.ldexp(float(s),e) for s in (1,-1) for e in (-1074,-1022,-150,-149,-134,-133,-127,-126,0,126,127,128,1023)]
    values += [float.fromhex(x) for x in ('0x1.fffffep+127','0x1.fep+127','0x1.fffffffffffffp+1023')]
    samples=sorted({v for x in values for v in [math.nextafter(x,math.inf),x,math.nextafter(x,-math.inf)] if math.isfinite(v)})
    for y in samples:
        for m in ['FP64','FP32','BF16']:
            ok=True
            if m!='FP64':
                try:
                    q=struct.pack('>f',y)
                    ok=(struct.unpack('>f',q)[0]==y) and (m=='FP32' or q[2:]==b'\0\0')
                except OverflowError:ok=False
            try:r=fn['decode'](bytes(504)+struct.pack('<d',y),m)
            except ValueError:need(not ok,'unexpected precision rejection')
            else:need(ok and F(r[-1],2**1074)==y,'incorrect precision')
            count['format_edges']+=1

    Q=2**266
    for p in (128,256,512,1024,2048,4096):
        for g in [0,1,Q//8-1,Q//8,Q//8+1,Q//4-1,Q//4,3*Q//8,Q-1,Q,Q+1,p*Q-1,p*Q,p*Q+1,65536*Q-2**153,712*Q,708*Q+190*(Q//256),708*Q+191*(Q//256)]:
            l,h=fn['bound'](g,p)
            if not g:
                need(l==h==1<<p,'origin')
            else:
                with localcontext() as c:
                    c.prec=max(360,120+p*31//100)
                    d=Decimal(-g)/Decimal(Q)
                    need(F(d)==F(-g,Q),'Decimal gap')
                    z=d.exp()
                    # Compare endpoints as exact rationals.
                    need(F(l,1<<p)<=F(z.next_minus()) and F(z.next_plus())<=F(h,1<<p),'reference enclosure')
            count['exp_endpoints']+=1
    checks=[]
    def vector(x,y=0):return (x*2**133,)+(0,)*62+(y*2**133,)
    def trial(tag,groups,values,want):
        z=struct.pack('<64d',values[0],*([0.]*62),values[1])
        r=fn['decision'](groups,z,'FP64')
        need(r['status']==want,tag)
        checks.append([tag,want,r['bits']])
    for eps in (-1,0,1):
        trial('tiny score '+str(eps),((0,1,vector(9)),(eps,1,vector(11))),(11,0),'FAIL' if eps<0 else 'PASS')
        trial('weight invisible '+str(eps),((0,1,vector(10)),(-65536*Q,1,vector(10+eps))),(11,0),'FAIL' if eps<0 else 'PASS')
    trial('last subnormal',((0,1,vector(10)),),(11,2.**-1074),'FAIL')
    trial('zero with smallest perturbation',((0,1,vector(0)),),(0,2.**-1074),'FAIL')
    for x in (-1,0,1):
        s=9. if not x else math.nextafter(9.,math.inf if x==1 else -math.inf)
        trial('3-4-5 joint '+str(x),((0,1,vector(6,8)),),(6,s),'FAIL' if x==1 else 'PASS')
    data=(json.dumps({'counts':dict(count),'boundary_checks':checks},sort_keys=True,indent=2)+'\n').encode()
    with out.open('xb') as f:f.write(data)
if __name__=='__main__':
    os.umask(0o077)
    main(*map(Path,sys.argv[1:]))

