"""Offline independent check. No compiler or external validator required for saved observations."""
import csv,io,sys,hashlib,json,subprocess,struct
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parent
inp=root/'inputs'; out=root/'results'
sys.path.insert(0,str(root/'checks'))
from reference import bounds,check
def read(p):return json.loads(p.read_bytes())
def digest(b):return hashlib.sha256(b).hexdigest()
def unpack(v,n):
    return tuple(map(F,struct.unpack('<%dd'%n,bytes.fromhex(v))))
def parse(data):
    rows={}; inputs=[]
    for line in data.decode('ascii').splitlines():
        a=line.split(' ')
        if a[0]!='R':
            inputs.append(line)
            if a[0]=='I': name=a[1]
            continue
        k=(name,('FP64','FP32','BF16')[int(a[1])],bool(int(a[2])))
        check(len(a)==12 and k not in rows,'incomplete or duplicate')
        check(a[3] in ('0','1') and int(a[4]) in range(4),'invalid decision')
        check((a[3]=='0')==(a[4]=='3'),'status')
        check(a[5:9]==[str(int(i==int(a[4]))) for i in range(4)],'head counts')
        check(k[2] or a[4] in ['0','3'],'fallback policy changed')
        rows[k]=a
    return inputs,rows
def classify(h,z,b,lo,hi):
    # Positive scalar target along coordinate 0. Endpoints suffice because
    # 100 ||z-t e0||^2 - t^2 and ||h-t e0||^2 are convex in t.
    dist=lambda v,t:(v[0]-t)**2+sum(x*x for x in v[1:])
    check(0<=lo<=hi and min(b)>=0 and sum(b[:4])<=b[5],'debits')
    check(all(100*dist(z,t)<=t*t for t in (lo,hi)),'10% relative test')
    check(all(dist(h,t)<=b[5]**2 for t in (lo,hi)),'pre-bound')
    check(sum((x-y)**2 for x,y in zip(h,z,strict=True))<=b[4]**2,'output bound')
    # Exact check of the separate sufficient inequality in the registered gate.
    a=sum((99*x-100*y)**2 for x,y in zip(h,z,strict=True))
    m=99*b[5]; delta=100*sum(x*x for x in z)-a-m*m
    check(delta>=0 and delta*delta>=4*a*m*m,'conditional gate')
    check(not any(z[1:]),'unexpected coordinates')
    return max(abs(z[0]/x-1)for x in (lo,hi)) if lo else None
def word(raw,mode):
    b=bytes.fromhex(raw)
    if mode=='FP64':return b[:8][::-1].hex()
    fw=struct.pack('<64f',*struct.unpack('<64d',b))
    check(struct.pack('<64d',*struct.unpack('<64f',fw))==b,'FP32 mismatch')
    if mode=='FP32':return fw[:4][::-1].hex()
    check(all(fw[i:i+2]==bytes(2)for i in range(0,256,4)),'BF16 mismatch')
    return fw[2:4][::-1].hex()
def make():
    for script,args,saved in [('reference.py',inp,'reference.json'),('verify_sum.py',inp/'cross','proof.json')]:
        d=subprocess.check_output([sys.executable,'-IBS',str(root/'checks'/script),str(args)])
        check(d==(root/'checks'/saved).read_bytes(),script)
    ref=read(root/'checks'/'reference.json')
    cases={(t['case'],t['mode'],t['fallback']):t for t in ref['rows']}
    targets={k:tuple(map(F,v))for k,v in ref['oracle_intervals'].items()}
    for name,q in [('tail_704',704),('tail_708',708),('tail_708_half',F(1417,2))]:
        targets[name]=bounds(F(q),1<<20)
    targets.update({'uniform':(F(1,132),)*2,'true_zero':(F(0),)*2})
    totals=Counter(); trials=[]; worst=F(0)
    for grid in ['defaults','router']:
        src=(inp/'cross'/('guard_'+grid+'.txt')).read_bytes()
        saved=(out/'O3'/(grid+'.txt')).read_bytes()
        check(saved==(out/'O0'/(grid+'.txt')).read_bytes(),'build disagreement')
        for tag in ['O3','O0']:
            data=read(out/tag/'build.json')
            check(data['runs'][grid]['transcript']==digest(saved),'receipt')
            check(data['variant_407']==read(out/'arithmetic.json')['variant_407'],'header identity')
        src_inputs,old=parse(src); new_inputs,new=parse(saved)
        check(src_inputs==new_inputs and list(old)==list(new),'input, order or weight change')
        reported=read(out/'O3'/(grid+'.json'))['candidate']
        check(len(new)==len(reported['rows']) and not reported['wrong_cases'],'Desktop outcomes')
        for (k,row),item in zip(new.items(),reported['rows'],strict=True):
            name,mode,fb=k
            check((name,mode,fb)==(item['case'],item['mode'],item.get('fallback',item.get('selective'))),'index')
            ok=row[3]=='1';prior=old[k][3]=='1';is45=k in cases
            check(ok==item['reported_ok'] and (not is45 or not prior),'membership')
            rec=dict(case=name,mode=mode,selective_fallback='on' if fb else 'off',
                cohort='new 45' if is45 else 'prior accepted' if prior else 'prior refusal',
                outcome='certified' if ok else 'refused',route=['fast','tier1A','tier1B','refused'][int(row[4])])
            if is45:
                check(ok==(cases[k]['status']=='possible'),'format ceiling')
                if not ok:
                    rec['minimum_exponent']=cases[k]['minpos_exponent']
                    check(F(cases[k]['upper_in_minpos'])<1,'not proven impossible')
                    rec['reason']='no representable output'
            if prior:
                check(ok and row[11]==old[k][11],'changed previous delivery')
                totals['same_accepted_bytes']+=1
            if ok:
                h,z,b=unpack(row[10],64),unpack(row[11],64),unpack(row[9],6)
                if grid=='router':
                    val=F(1,1<<48) if name in ('near_unit_pair','near_one_page') else F(1)
                    lo=hi=val
                elif name.startswith('constant_'):lo=hi=F(1)
                else:lo,hi=targets[name]
                err=classify(h,z,b,lo,hi)
                w=word(row[11],mode)
                check(digest(bytes.fromhex(row[11]))==item['output_f64le_sha256'],'delivered hash')
                rec.update(first_word='0x'+w,first_value=str(float(z[0])),
                   relative_error_percent='' if err is None else format(float(err*100),'.12g'),
                   bound_hex=float(b[5]).hex())
                if is45:
                    check(w==cases[k]['mode_bits'],'word differs from reference')
                    worst=max(worst,err);totals['recovered_45']+=1
                    totals['recovered_fallback_'+rec['selective_fallback']]+=1
                elif not prior:totals['extra_old_refusals']+=1
                totals['delivered']+=1
            else:
                check(not prior and row[-2:]==['-','-'],'invalid refusal')
                totals['refused']+=1
                if is45:totals['impossible_45']+=1
            trials.append(rec)
    check(totals==dict(same_accepted_bytes=78,delivered=99,refused=81,
           recovered_45=15,impossible_45=30,extra_old_refusals=6,
           recovered_fallback_on=9,recovered_fallback_off=6),'totals')
    # Wrong result, off-axis component, understated bound and false zero.
    def vec(t,u=0):return (F(t),F(u))+(F(0),)*62
    for v,t in [(vec('1.25'),F(1)),(vec(1,1),F(1)),(vec('1.01'),F(1)),(vec(0),F(1,1<<1080))]:
        try:classify(v,v,(F(0),)*6,t,t)
        except ValueError:continue
        raise ValueError('negative control')
    csvfile=io.StringIO()
    fields='case mode selective_fallback cohort outcome route first_word first_value relative_error_percent bound_hex minimum_exponent reason'.split()
    writer=csv.DictWriter(csvfile,fieldnames=fields,lineterminator='\n')
    writer.writeheader();writer.writerows(trials)
    result=dict(counts=totals,arithmetic_negative_controls=4,agreement='-O0 and -O3, both raw transcripts equal',
            limit='1/10',worst_recovered_relative_upper_exact=str(worst),worst_recovered_percent=float(100*worst),
            provisional='finite A1 CPU comparison only',production='HOLD')
    return {'rows.csv':csvfile.getvalue().encode(),'recovery.json':(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()}
if __name__=='__main__':
    target=out
    if len(sys.argv)>1:
        target=Path(sys.argv[1])
        target.mkdir(mode=0o700)
    for name,data in make().items():
        if target!=out:(target/name).write_bytes(data)
        check((target/name).read_bytes()==data,name)
    print('PASS  15/45 strict recoveries, 30 format exclusions, 78 prior vectors unchanged, 6 extra recovered.')
    subprocess.run([sys.executable,'-IBS',str(root/'optional/scaled.py')],check=True)
