"""Self-contained controls. All RKV1 payloads here are synthetic."""
from fractions import Fraction as F
import math, struct, tempfile, json
from pathlib import Path
from five import expbox, compare, validate, evaluate, convert, decode, split, adjudicate
from sealed import need, save, sha
from trace import check_cell, gate, vector, cases, math_audit

def reject(fn):
    try: fn()
    except ValueError:return
    raise AssertionError('accepted altered evidence')

def positive_series(x,bits):
    """Independent rational e^x bracket. Geometric tail after decreasing ratios."""
    total=term=F(1)
    if not x: return F(1),F(1)
    for n in range(1,4097):
        term*=x/n
        total+=term
        if x<n+2:
            remainder=(term*x/(n+1))/(1-x/(n+2))
            if remainder*(1<<(bits+30))<total:
                return total,total+remainder
    raise AssertionError('series ceiling')

def check_exponentials():
    trials=0
    for p in (96,192,384):
        for x in (F(0),F(1,2**266),F(1,64),F(1,16),F(1,16)+F(1,2**49),
                  F(1,2),F(1),F(3),F(31,4),F(17),F(32),F(p)-F(1,256),F(p),F(p+1)):
            d=x*(1<<266); need(d.denominator==1,'dyadic control')
            l,u=expbox(int(d),p)
            small,large=positive_series(x,p)
            need(l*large<=1<<p and u*small>=1<<p and 0<=u-l<=2,'exponential enclosure')
            trials+=1
    return trials

def row64(fields,typ='H'):
    vals=[0]*64
    for c,x in fields.items():vals[c]=x
    if typ=='H':
        out=[]
        for x in vals:
            word=int.from_bytes(struct.pack('>f',x),'big')
            need(word%65536==0,'exact BF16 fixture')
            out.append(word>>16)
        return struct.pack('<64H',*out)
    return [struct.pack('>d',x).hex() for x in vals]

def near(x):
    if x==0:return 0.
    step=F(2)**(math.frexp(float(x))[1]-8)
    return float(round(x/step)*step)

def fixture(m):
    t,q,g=m['T'],m['H_q'],m['H_kv']
    prefix=struct.pack('<4s7I',b'RKV1',t,q,g,64,m['layer_idx'],4,m['cold_pages'])
    Q=b''.join(row64({0:h+1,1:-2}) for h in range(q))
    K=(row64({1:3})*(t//2)+row64({0:1,1:3})*(t//2))*g
    V=b''.join(row64({i+1:i+1,63:-1})*(t//2)+row64({0:1,i+1:i+1})*(t//2) for i in range(g))
    return prefix+Q+K+V

def build(folder,selected,rows):
    fake={}; controls={}; references={}
    for i,(name,m) in enumerate(selected.items()):
        blob=fixture(m)
        label='synthetic-'+str(i)+'.rkv'
        spec=dict(m,file=label,sha256=sha(blob))
        need(len(blob)==spec['bytes'] and spec['sha256']!=m['sha256'],'synthetic distinction')
        validate(spec,blob);save(folder/label,blob)
        fake[label]=spec
        for n,l,h in rows:
            if n!=name:continue
            # Direct analytic target independent of the scorer. Half of rows have
            # score -6, the rest -6+(h+1). Use the positive series for their ratio.
            a,b=positive_series(F(h+1),160)
            low,high=a/(1+a),b/(1+b)
            kv=(h*m['H_kv'])//m['H_q']
            mid=(low+high)/2
            values={0:mid,63:mid-1,kv+1:kv+1}
            z=row64({c:near(x) for c,x in values.items()},'d')
            r=dict(file=label,layer=l,head=h,fmt='BF16',delivered=True,T=m['T'],
                rkv_sha256=spec['sha256'],nominal_f64_hex=row64(values,'d'),delivered_f64_hex=z,
                delivered_z64le_sha256=sha(vector(z)),cpu_b5_budget=dict(
                b_weight_hi=1e-14,b_arith_hi=1e-14,b_output_hi=1/128,all_v_zero=False))
            k=(label,l,h);controls[k]=r
            references[k]=(kv,{0:(low,high),63:(low-1,high-1),kv+1:(kv+1,kv+1)})
    return fake,controls,references

def trial(root):
    _,_,_,selected,_,_,refs,_,rows=cases(root)
    count=check_exponentials()
    sample=next(iter(rows.values()))
    reject(lambda: gate(dict(sample,gpu_certified=True)))
    reject(lambda: gate(dict(sample,gpu_budget={'E_total_hi':1.0,'h_norm_lo':11.})))
    reject(lambda: gate(dict(sample,cpu_kulisch_attempted=True)))
    reject(lambda: math_audit(dict(sample,cpu_b5_budget=dict(sample['cpu_b5_budget'],b_output_hi=1e-50))))
    reject(lambda: math_audit(dict(sample,cpu_b5_budget=dict(sample['cpu_b5_budget'],b_weight_hi=10))))
    need(check_cell(1+1/256,1.) and check_cell(-1-1/256,-1.),'ties even')
    reject(lambda: check_cell(1+1/256,1+1/128))
    reject(lambda: check_cell(-1-1/256,-1-1/128))
    reject(lambda: convert([0x7f80]*64))
    # Exact 10%, immediately beyond, zero and an unresolvable loosened box.
    vec=lambda x:[F(x)]+[F(0)]*63
    exact=lambda x:[(F(x),F(x))]+[(F(0),F(0))]*63
    decision=lambda box,z:compare(box,vec(z),vec(z),(F(1),F(1)))['relative_10_percent']
    need(decision(exact(10),11)==decision(exact(10),9)=='PASS','closed endpoints')
    need(decision(exact(10),11+F(1,2**65))=='FAIL','strict excess')
    need(decision(exact(0),0)=='PASS' and decision(exact(0),F(1,2**133))=='FAIL','zero semantics')
    need(decision([(F(9),F(11))]+exact(0)[1:],10)=='HOLD','wide enclosure')
    with tempfile.TemporaryDirectory(prefix='lantern-f15-synthetic-') as td:
        folder=Path(td)
        before=evaluate(folder,selected,rows)
        need(before['state']=='HOLD' and not before['rows'] and len(before['inputs_with_issues'])==5,'empty')
        fake,controls,references=build(folder,selected,rows)
        result=evaluate(folder,fake,controls)
        need(result['state']=='PASS' and len(result['rows'])==15,'fixture result')
        for res in result['rows']:
            k=res['file'],res['layer'],res['query_head']
            kv,values=references[k]
            need(res['kv_head']==kv,'GQA routing')
            for j,(lower,upper) in enumerate(res['enclosures']):
                a,b=values.get(j,(0,0))
                need(F(lower)<=a<=b<=F(upper),'analytic target')
        key=next(iter(controls));r=controls[key];meta=fake[r['file']]
        raw=(folder/r['file']).read_bytes()
        reject(lambda: validate(meta,raw[:-1]))
        header=b'RKV2'+raw[4:]
        reject(lambda: validate(dict(meta,sha256=sha(header)),header))
        reject(lambda: adjudicate(raw,meta,dict(r,rkv_sha256='0'*64)))
        badz=r['delivered_f64_hex'][:]; badz[-1]=struct.pack('>d',8).hex()
        bad=dict(r,delivered_f64_hex=badz,delivered_z64le_sha256=sha(vector(badz)))
        wrong=adjudicate(raw,meta,bad)
        need(wrong['relative_10_percent']==wrong['aggregate_final_charge']=='FAIL' and
             wrong['aggregate_nominal_charge']=='PASS','final coordinate')
        # Tiny stated pre-delivery budget can fail while the delivery is accurate.
        tight=dict(r,cpu_b5_budget=dict(r['cpu_b5_budget'],b_weight_hi=0,b_arith_hi=0))
        result2=adjudicate(raw,meta,tight)
        need(result2['relative_10_percent']=='PASS' and result2['aggregate_nominal_charge']=='FAIL','claims distinct')
        swapped=dict(fake); swapped[r['file']]=dict(meta,sha256='0'*64)
        out=evaluate(folder,swapped,controls)
        need(out['state']=='HOLD' and not out['rows'] and out['inputs_with_issues']=={r['file']:'SHA256'},'hash binding')
    return dict(synthetic_only=True,full_geometry_bytes=sum(m['bytes'] for m in fake.values()),known_heads=15,
        enclosed_coordinates=960,score_value_pairs=sum(r['T'] for r in controls.values()),exponential_boxes_crosschecked=count,
        thresholds='exact edges, over-edge, exact zero, nonzero on zero, straddling HOLD',
        rejected=['false GPU success','switched GPU threshold','unexpected refinement','undercharged output',
        'oversized weight','two incorrect ties','nonfinite BF16','truncated input','bad header with new SHA',
        'mispaired identity','altered coordinate 63','zero pre-delivery charge on accurate answer','wrong input SHA','missing captures'],
        recorded_numerical_targets_tested=0)
