"""Recheck the sealed measurements without importing either producer or the old judge.
Run from a fresh branch root. Coordinates use integers in units of 2^-1074.
Only the historical label for weight and full evidence comes from the replayed ledger.
"""
import csv, hashlib, json, os, struct, sys
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
ROOT=Path('verified/rc1')
K=1<<1074
H=lambda x:hashlib.sha256(x).hexdigest()
def need(t,m):
    if not t:raise ValueError(m)
def out(p,b):
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(H(p.read_bytes())==H(b),'saved bytes')
def line(o):return (json.dumps(o,sort_keys=True,separators=(',',':'))+'\n').encode()
@cache
def units(word):
    sign=1-2*(word>>63)
    e=(word>>52)&2047;f=word&((1<<52)-1)
    need(e<2047,'infinite or NaN')
    return sign*(f+(int(e!=0)<<52))*(1<<max(0,e-1))
def binary64(hexdata,n):
    b=bytes.fromhex(hexdata)
    need(len(b)==n*8,'width')
    return [units(v) for (v,) in struct.iter_unpack('<Q',b)]
def as_format(z,m):
    raw=bytes.fromhex(z)
    need(len(raw)==512,'final 64 raw words')
    if m=='FP64':return z
    f=struct.pack('<64f',*struct.unpack('<64d',raw))
    need(struct.pack('<64d',*struct.unpack('<64f',f))==raw,'lossless final f32')
    if m=='FP32':return f.hex()
    need(m=='BF16' and all(f[x:x+2]==b'\0\0' for x in range(0,256,4)),'lossless final bf16')
    return b''.join(f[x+2:x+4] for x in range(0,256,4)).hex()
def interval_verdict(vec,axis,lo,hi,radius=None):
    # Scale by 2^1074. For accuracy use 100*sum((v_i-t_i)^2) - t^2.
    # For proxy use sum((v_i-t_i)^2) - r^2. Both are strictly convex in t.
    norm=sum(x*x for x in vec)
    if radius is None:a,b,c=99,-200*vec[axis],100*norm
    else:a,b,c=1,-2*vec[axis],norm-radius*radius
    def sign_at(u):
        n,d=u.as_integer_ratio()
        return a*n*n+b*n*d+c*d*d
    if max(sign_at(lo),sign_at(hi))<=0:return 'PASS'
    vertex=min(hi,max(lo,Q(-b,2*a)))
    s=sign_at(vertex)
    if s>0 or (s==0 and lo!=hi and vertex in (lo,hi)):return 'FAIL'
    return 'HOLD'
def main(dest):
    os.umask(0o077)
    rawpath=ROOT/'evidence/raw.txt'
    with rawpath.open('rb') as h:need(hashlib.file_digest(h,'sha256').hexdigest()=='8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66','capture pin')
    refs=(ROOT/'frozen/reference.jsonl').read_bytes()
    need(H(refs)=='6cf8dd7c20de2cdd284c026786bad28fa4aeb5109e71368c1c89fb8405697976','reference')
    ref=[json.loads(x) for x in refs.splitlines()]
    test=Path('fresh-rc2/Lantern-Evidence-Auditor-v1.3.0-rc2-preflight.1/results/expected-407.json')
    frozen=json.loads(test.read_bytes())['t']
    cases=frozen['rows']
    rows=list(csv.DictReader((ROOT/'results/rows.csv').open()))
    frames=[json.loads(s) for s in Path('pinned-intake/FRAME-IDENTITIES.jsonl').read_bytes().splitlines()]
    need(len(cases)==len(rows)==3708 and len(ref)==len(frames)==618,'counts')
    decisions=Counter();repeat={};q112=[];guards=[];signed=[];measured=[];sum_equal=0
    with rawpath.open('rt',encoding='ascii',newline='') as f:
        for i,r in enumerate(ref):
            chunk=[next(f) for _ in range(19)]
            need(all(x.endswith('\n') and '\r' not in x for x in chunk),'LF')
            b=[x.split() for x in chunk]
            hdr=b[0]
            stored=bytes.fromhex(hdr[3]);s=H(stored)
            q=b''.join(b'\0\0'+stored[u:u+2] for u in range(0,128,2))
            need(hdr[:2]==['I',str(i)] and len(stored)==33920 and r['stored_sha256']==s and hdr[2]==q.hex() and H(q)==r['query_fp32_sha256'],'input')
            p=[]
            for j,x in enumerate(b[1:9]):
                need(x[:3]==['P',str(i),str(j)],'framing order')
                data=b'' if x[-1]=='-' else bytes.fromhex(x[-1])
                need(len(data)==int(x[3]) and [j,len(data),H(data)]==frames[i]['packets'][j],'packet digest')
                p.append(struct.pack('<I',len(data))+data)
            frame=H(b''.join(p))
            need(frame==frames[i]['wire_sha256'] and H(q)==frames[i]['query_sha256'] and s==frames[i]['stored_sha256'],'physical identity')
            axis=r['active_coordinate']
            l,u,kind=r['target'];lo=K*Q(l);hi=K*Q(u)
            need((lo<hi and kind=='open') or (lo==hi and kind=='point'),'ref endpoint semantics')
            # Refusal diagnostics refer to an inferred fast product, never a return.
            neg_under=None
            if r['parameters']['family']=='tail':
                v=struct.unpack('<8448H',stored[128+132*128:])
                locations=[j for j,w in enumerate(v) if w&0x7fff]
                if locations:
                    need(len(locations)==1 and locations[0]%64==axis,'tail geometry')
                    j=locations[0]//64
                    amp=Q(struct.unpack('<f',struct.pack('<I',v[locations[0]]<<16))[0])
                    mids=binary64(b[15][3],132)
                    prod=mids[j]*amp
                    if -Q(1,2)<prod<0:
                        neg_under={'V_row':j,'amplitude':str(amp),'center_units':mids[j],'exact_product_in_2^-1074_units':str(prod)}
            for t,x in enumerate(b[9:15]):
                j=i*6+t;row=rows[j];guess=cases[j]
                m=('FP64','FP32','BF16')[t//2];fb=t%2==0
                key=[i,s,m,fb];id=str(i)+'/'+m+('/on' if fb else '/off')
                need(x[:4]==['R',str(i),str(t//2),str(int(fb))] and len(x)==21 and x[4] in ['0','1'],'request')
                need(key==[int(row['index']),row['stored_sha256'],row['mode'],row['fallback']=='1']==[guess['index'],guess['stored'],guess['format'],guess['fallback']] and id==guess['id'],'comparison key')
                need(H(chunk[9+t].encode())==row['raw_sha256'],'row bytes')
                uk=(s,m,fb)
                body=(q,frame,x[4:])
                if uk in repeat:need(repeat[uk]==body,'repeated input changed response')
                else:repeat[uk]=body
                money=binary64(x[17],6)
                need(min(money)>=0 and sum(money[:4])<=money[5],'ordered nonnegative precharges')
                yes=x[4]=='1'
                item=dict(key=key,request=row['key'],capture_row_sha256=row['raw_sha256'],wire_sha256=frame,query_sha256=H(q),bound_f64le=x[17],nominal_f64le=None,observed_final_f64le=None,exact_requested_reencoding=None,archived_fixture_evidence=row['fixture_evidence'])
                diag=bool(neg_under and money[3]==0 and not yes)
                if yes:
                    y=binary64(x[19],64);z=binary64(x[20],64)
                    accuracy=interval_verdict(z,axis,lo,hi)
                    proxy=interval_verdict(y,axis,lo,hi,money[5])
                    output='PASS' if sum((a-b)**2 for a,b in zip(y,z))<=money[4]**2 else 'FAIL'
                    item.update(nominal_f64le=x[19],observed_final_f64le=x[20],exact_requested_reencoding=as_format(x[20],m))
                    category='wrong' if accuracy=='FAIL' else ('accurate_false_proxy' if proxy=='FAIL' else ('witness_pass' if row['fixture_evidence']=='PASS' else 'accurate_proxy_bad_weights'))
                    if category=='witness_pass':guards.append(key)
                    if y==z:sum_equal+=1
                else:
                    need(x[19:]==['-','-'] and row['fixture_evidence']=='NO_DELIVERY','no credited return')
                    accuracy=proxy=output='NA';category='refused'
                    if diag:signed.append(dict(key=key,**neg_under,reported_arithmetic_charge=0,delivered=False))
                need([accuracy,proxy,output]==[row['accuracy'],row['proxy'],row['output_diagnostic']],'replay decision')
                need(guess['expectation_only']==category and guess['feasible']==row['attainable'] and guess['reversed']==(row['reversed_weights'] not in ('NA','0')) and guess['inferred_diagnostic']==diag,'sealed prediction')
                item.update(accuracy=accuracy,proxy=proxy,output_charge=output,delivered=yes,inferred_signed_zero_refusal=diag)
                measured.append(line(item));decisions[category]+=1
        need(f.read()=='','no trailing data')
    need(H(b''.join(line(k) for k in guards))==frozen['guardHash'] and len(guards)==324 and len({tuple(k[1:]) for k in guards})==252,'full evidence')
    need(len(repeat)==3420 and len(signed)==36 and {x['key'][0] for x in signed}=={89,192,295,397,500,603},'refused diagnostics')
    answer=b''.join(measured)
    info=dict(scope='Fresh integer check of all original raw decisions and words against the pinned reference. Weight and full labels retained from the verified 17 reports. The stored f64 delivery is re-encoded only if it widens back to the exact original bits. This check does not infer an unrecorded rounding path.',
        divisions='Integer units 2^-1074 and rational endpoints. Exact relative limit 1/10. Convex interval maximum at endpoints, minimum at the constrained vertex.',
        sealed_expectation_sha256=H(test.read_bytes()),actual_vs_sealed_rows=3708,category_differences=0,decisions=decisions,
        raw_repeated_settings_compared=3708-len(repeat),raw_repeat_disagreements=0,
        delivery_pairs_of_64=3708-decisions['refused'],numerically_identical_nominal_and_final=sum_equal,final_reencoding_bitwise_roundtrip=2700,
        signed_zero_diagnostic_counts=len(signed),signed_zero_interpretation='The exact logged fast center times the one nonzero stored V coordinate lies in (-2^-1075,0) while the logged arithmetic charge is zero. The negative zero product is inferred under FP64 nearest rounding, without any refusal counted as delivered.',
        archived_body_file_sha256=H(answer),status='PASS')
    dest.mkdir(mode=0o700)
    out(dest/'raw-results.jsonl',answer);out(dest/'diagnostics.jsonl',b''.join(map(line,signed)))
    out(dest/'readback.json',(json.dumps(info,indent=2)+'\n').encode())
    print(json.dumps(info,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
