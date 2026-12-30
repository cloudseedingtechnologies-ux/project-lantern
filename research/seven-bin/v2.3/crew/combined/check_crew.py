"""Offline read-only check, CPython 3.12 standard library. Three original ZIPs.
Run python3 -IBS check_crew.py carbon.zip cobalt.zip desktop.zip > facts.json
Uses no code from any archive. All numerical acceptance decisions use integers.
"""
import sys,struct,hashlib,json,csv,io,re
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from collections import Counter
from zipfile import ZipFile

PINS=['a6b5cdd685002c3e2c7cfdaaaa30be522b6693207574ed26cbd80e40cded2591',
      '0e266c6751a234682e734ee50e928bae0663646dc8ddac382bbac9ee70814f89',
      '6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34']
def need(ok,*what):
    if not ok:raise ValueError(what)
def sha(b):return hashlib.sha256(b).hexdigest()
def find(z,suffix):
    hits=[n for n in z.namelist() if n.endswith(suffix)]
    need(len(hits)==1,suffix,hits)
    return z.read(hits[0])
def sub(z,suffix):
    return ZipFile(io.BytesIO(find(z,suffix)))
def manifest(z,prefix='',all_files=True):
    rows=z.read(prefix+'SHA256SUMS').decode().splitlines()
    names=set()
    for item in rows:
        dig,f=item.split(None,1)
        p=prefix+f.removeprefix('./')
        need(p not in names and sha(z.read(p))==dig,p)
        names.add(p)
    if all_files:
        need(set(z.namelist())==names|{prefix+'SHA256SUMS'} and len(z.namelist())==len(names)+1,'coverage')
    return len(rows)
def archive(i):
    raw=Path(sys.argv[i+1]).read_bytes()
    need(sha(raw)==PINS[i],sys.argv[i+1])
    return ZipFile(io.BytesIO(raw))

# Positive dyadic weights in units 2^-1536, values in units 2^-133,
# output vectors and all finite binary64 budgets in units 2^-1074.
K=1<<1536
B=1<<133
U=1<<1074
fmts={'FP64':(8,52,11,1074),'FP32':(4,23,8,149),'BF16':(2,7,8,133)}
@lru_cache(None)
def val(raw,mode):
    n,m,e,_=fmts[mode]
    sign=raw>>(8*n-1); expo=(raw>>m)&((1<<e)-1)
    need(sign<=1 and expo<(1<<e)-1,'nonfinite or bad format')
    return (-1 if sign else 1)*((raw&((1<<m)-1)) + ((1<<m) if expo else 0))<<max(0,expo-1)
def val64(x):return val(int(x,16),'FP64')
@lru_cache(None)
def vector(s,mode='FP64',byteorder='big'):
    n,m,e,p=fmts[mode]
    b=bytes.fromhex(s);need(len(b)==64*n,'vector width')
    return tuple(val(int.from_bytes(b[i:i+n],byteorder),mode)<<(1074-p) for i in range(0,len(b),n))
@lru_cache(None)
def expminus(g):
    # g in units of 2^-266. Expand exp(-g/65536) on [0,1].
    need(0<=g<=1<<282,'gap')
    if g==0:return (K,K)
    x=F(-g,1<<282)
    v=t=F(1)
    for j in range(1,257):
        t*=x/j;v+=t
        if j==255:lo=v*K//1
    hi=-((-v*K)//1)
    for _ in range(16):
        lo=lo*lo//K;hi=-((-hi*hi)//K)
    need(0<=lo<=hi<=K and hi>0,'weight')
    return lo,hi

@lru_cache(None)
def dyad(n,d,up):
    # directed rounded nonnegative n/d to finite binary64, as U-scale integer
    need(n>=0 and d>0,'ratio')
    x=n*U
    shift=max(0,(x//d).bit_length()-53)
    den=d<<shift
    return (-((-x)//den) if up else x//den)<<shift
def word(v):
    k=max(v.bit_length()-53,0)
    w=(v>>k)+(k<<52)
    need(val(w,'FP64')==v,'word')
    return w

@lru_cache(None)
def proof(gaps):
    # Candidate transcript from independent exponential intervals. Only the
    # complete digest match authorizes associating it with a recorded row.
    es=[expminus(g) for g in gaps]
    denlo=sum(x for x,y in es);denhi=sum(y for x,y in es)
    de=[(dyad(a,K,False),dyad(b,K,True)) for a,b in es]
    s=t=0
    for a,b in de:
        s=dyad(s+a,U,False); t=dyad(t+b,U,True)
    low=[dyad(a,t,False) for a,b in de]
    high=[dyad(b,s,True) for a,b in de]
    need(s*K<=denlo*U and t*K>=denhi*U and sum(low)<=U<=sum(high),'denom')
    for i,(a,b) in enumerate(es):
        need(low[i]*denhi<=a*U and high[i]*denlo>=b*U and high[i]>0,'containment')
    buf=b''.join(word(x).to_bytes(8,'little') for x in low+high)
    return sha(buf),(s,t,low[0],high[0],min(high)),denlo,denhi

@lru_cache(None)
def old_fast(gaps,recorded):
    # Frozen center/radius transcript witnesses, indexed by the tied maxima.
    # Constants are empirical dyadic encodings for this packet only.
    # Verify both the 264-word transcript digest and its analytical containment.
    n=gaps.count(0)
    head=gaps.index(0)
    if n==131:
        base=0x3f7f44659e4a4271
        step={0:356,4:360,131:364}[gaps.index(max(gaps))]
        rad=word(step<<(1074-61))+1
    else:
        base={1:0x3ff0000000000000,2:0x3fe0000000000000}[n]
        step={(1,0):1058,(1,4):1026,(1,131):10,(2,0):527,(2,4):511,(2,1):265}[(n,head)]
        rad=word(step<<(1074-54))+1
    small=(0x162084f29d7e,11) if max(gaps)==(708*256+190)<<258 else (0,0)
    pairs=[small if g else (base,rad) for g in gaps]
    buf=struct.pack('<264Q',*(x for arr in zip(*pairs) for x in arr))
    need(sha(buf)==recorded,'legacy digest')
    match=proof(gaps)
    ld,ud=match[2:]
    failed=0
    for (m,r),g in zip(pairs,gaps):
        lo,hi=expminus(g)
        centre=val(m,'FP64');radius=val(r,'FP64')
        if centre==radius==0:
            # Exact exp of any finite score is strictly positive even when
            # the rational enclosure has lower endpoint zero.
            failed+=1
        else:
            need((centre-radius)*ud<=lo*U and (centre+radius)*ld>=hi*U,'legacy nonzero containment')
    return failed,pairs[0]

def target(rec):
    row=struct.unpack('<16960H',rec)
    q=[(i,val(w,'BF16')) for i,w in enumerate(row[:64]) if w&32767]
    z=[sum(t*val(row[64+64*i+j],'BF16') for j,t in q) for i in range(132)]
    peak=max(z)
    gaps=tuple(peak-a for a in z)
    pdig,words,lo,hi=proof(gaps)
    left=[0]*64;right=[0]*64
    for i,g in enumerate(gaps):
        a,b=expminus(g)
        for j,w in enumerate(row[8512+64*i:8512+64*(i+1)]):
            if w&32767:
                v=val(w,'BF16')
                left[j]+=min(a*v,b*v);right[j]+=max(a*v,b*v)
    return pdig,words,(lo,hi,tuple(left),tuple(right)),gaps

def sq_range(a,b):
    return (0 if a<=0<=b else min(a*a,b*b), max(a*a,b*b))
@lru_cache(None)
def err(truth,z):
    ld,ud,lo,hi=truth
    emin=emax=nmin=nmax=0
    for a,b,q in zip(lo,hi,z):
        if not (a or b or q):continue
        a*=U;b*=U
        m,M=sq_range(a,b);nmin+=m;nmax+=M
        dq=q*B
        m,M=sq_range(a-max(ld*dq,ud*dq),b-min(ld*dq,ud*dq))
        emin+=m;emax+=M
    return nmin,nmax,emin,emax
def check_row(r,summary,is_new,counts):
    dig,words,truth,gaps=summary
    mode=r['mode']
    if not r['ok']:
        need(not r['returned_z_native_hex'] and not r['returned_z_f64_hex'],'defer')
        if is_new:
            # A single nonzero coordinate. Every finite output word is an integer multiple of u.
            mn,mx,_,_=err(truth,(0,)*64)
            u=1<<(1074-fmts[mode][-1])
            bounds=[(a,b) for a,b in zip(*truth[2:]) if a or b]
            need(len(bounds)==1 and mn>0,'single axis',r['req_id'])
            a,b=sorted(map(abs,bounds[0]))
            ceil_lo=-((-9*a*U)//(10*u*B*truth[1]))
            floor_hi=(11*b*U)//(10*u*B*truth[0])
            need(ceil_lo>floor_hi,'unsolved refusal',r['req_id'])
            counts['gap_after_'+str(floor_hi)+'_units_'+mode]+=1
            counts['impossible_'+mode]+=1
        return 'defer'
    z=vector(r['returned_z_native_hex'],mode,'little' if is_new else 'big')
    need(z==vector(r['returned_z_f64_hex']),'widened disagreement')
    counts['outputs_checked']+=1
    nm,nM,em,eM=err(truth,z)
    correct=100*eM<=nm
    need(correct or 100*em>nM,'inconclusive')
    if correct:counts['pass_'+mode]+=1
    if not correct:
        need(not any(z) and nm>0,'unexpected false answer')
        counts['false_zero']+=1
    if not is_new:
        if r['status']=='CertifiedFastPath':
            fails,first=old_fast(gaps,r['proof_sha256'])
            need(first==(int(r['w0_mid'],16),int(r['w0_rad'],16)),'first pair')
            counts['legacy_fast_matched_transcripts']+=1
            if fails:
                counts['legacy_fast_invalid_weight_intervals']+=fails
                counts['legacy_fast_invalid_rows_'+('accurate' if correct else 'wrong')]+=1
            else:counts['legacy_fast_weights_contained']+=1
        if not correct:need(r['status']=='CertifiedFastPath','nonfast')
        h=vector(r['nominal_y_f64_hex'])
        ep=val64(r['e_pre_bits']);eo=val64(r['b_output_bits'])
        if err(truth,h)[2]>(ep*B*truth[1])**2:counts['nominal_bound_refuted']+=1
        if sum((x-y)**2 for x,y in zip(h,z))>eo**2:counts['output_bound_refuted']+=1
    if is_new:
        if mode=='FP64' and r['index'] in (64,90):
            need(abs(z[0])>=1<<52,'normal')
        need(r['proof_sha256']==dig,'proof digest',r['index'],dig,r['proof_sha256'])
        need(tuple(val64(r[k]) for k in ('sum_lo','sum_hi','w0_lo','w0_hi','min_whi'))==words,'proof fields')
        counts['proof_hash_matches']+=1
        counts['contained_weight_pairs']+=132
        h=vector(r['nominal_y_f64_hex'])
        ep=val64(r['e_pre_bits']);eo=val64(r['b_output_bits'])
        parts=[val64(r[k]) for k in ('b_repr_bits','b_weight_bits','b_prog_bits','b_arith_bits')]
        need(min(parts)>=0 and sum(parts)<=ep and eo>=0,'parts')
        need(err(truth,h)[3]<=(ep*B*truth[0])**2,'nominal bound',r['req_id'])
        need(sum((x-y)**2 for x,y in zip(h,z))<=eo**2,'output bound')
        X=sum((99*x-100*y)**2 for x,y in zip(h,z));Y=(99*ep)**2
        H=100*sum(y*y for y in z)-X-Y
        need(H>=0 and H*H>=4*X*Y,'exact ball',r['req_id'])
        counts['nominal_output_and_exact_ball_pass']+=1
    return 'right' if correct else 'wrong'

def obtain_inputs(rc):
    zp=sub(rc,'LanternInputs-20261227T193738Z-21105ae574e3ef96.zip')
    raw=zp.read('payload/inputs.dat');wire=zp.read('payload/wire.bin')
    need(sha(raw)=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167' and
         sha(wire)=='68698f5f223a1edf8e3dd478d31456a55a338ed1c8b17fc1f55f23cac20cfbdd','inputs')
    idx=list(csv.DictReader(zp.read('payload/fixtures.csv').decode().splitlines()))
    need(len(idx)==618 and len(raw)==4+618*33920 and int.from_bytes(raw[:4],'little')==618,'size')
    out=[]
    for i,r in enumerate(idx):
        rec=raw[4+i*33920:4+(i+1)*33920]
        q=b''.join(b'\0\0'+rec[j:j+2] for j in range(0,128,2))
        pos=int(r['wire_offset']);w=wire[pos:pos+int(r['wire_bytes'])]
        need(i==int(r['index']) and sha(rec)==r['stored_sha256'] and sha(q)==r['query_sha256']
            and sha(w)==r['wire_sha256'],'input id')
        out.append(target(rec))
    return idx,out

def carbon(z,rc,d):
    dm=json.loads(z.read('DRIVE_MANIFEST_419_TO_437.json'))['verified_drive_files']
    need(len(dm)==19,'side manifest')
    cnt=0
    for r in dm:
        if r['name'].endswith('.zip'):continue
        x=z.read(r['name'])
        need(len(x)==r['bytes'] and sha(x)==r['sha256'],'manifest')
        cnt+=1
    need(cnt==18,'pin count')
    lean={}
    for i in (427,431):
        src=z.read(next(s for s in z.namelist() if s.startswith(str(i)+'_'))).decode()
        names=re.findall(r'^theorem\s+(\w+)',src,re.M)
        printed=re.findall(r'^#print axioms\s+\w+\.(\w+)',src,re.M)
        need(names==printed and len(names)==40,'lean declaration count')
        lean[i]=len(names)
    idx,truth=obtain_inputs(rc)
    for j in (73,74):
        dl,du,L,H=truth[j][2]
        u,v=sorted([abs(L[0]),abs(H[0])])
        need(3405*B*du<1000*U*u and 1000*U*v<3406*B*dl,'witness',j)
    rows=[json.loads(b) for b in find(d,'/expected/serial/serial.jsonl').splitlines()]
    need(len(rows)==3708,'Desktop length')
    misses={(r['index'],r['format'],bool(r['fallback'])):r['raw_sha256'] for r in rows if r['exact']=='FAIL' and r['host']=='PASS'}
    need(len(misses)==864 and sha(b''.join(bytes.fromhex(misses[k]) for k in misses))==
        '4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b','Desktop misses')
    out={};corrected=[];status={}
    for p in sorted(x for x in z.namelist() if x.endswith('.ndjson')):
        new='corrected' in p;hold='_true_' in p
        counter=Counter();wrong={};accepted={};ids=[];states=[];distinct=set()
        for i,line in enumerate(z.open(p)):
            r=json.loads(line)
            j=i//6;k=idx[j]
            need(r['index']==j and r['req_id']==i and r['mode']==('FP64','FP32','BF16')[(i//2)%3] and
                r['fallback']==(i%2==0) and r['quarantine_tier1b']==hold and r['wire_words_eq'] and
                all(k[key]==r[key] for key in ['stored_sha256','query_sha256','wire_sha256']),'identity')
            counter[r['status']]+=1
            key=(j,r['mode'],r['fallback']);ids.append(key)
            st=check_row(r,truth[j],new,counter)
            states.append(st)
            if st=='wrong':wrong[key]=sha(line)
            if st!='defer':
                accepted[key]=(r['returned_z_native_hex'],r['proof_sha256'])
                distinct.add(r['proof_sha256'])
        need(len(ids)==len(set(ids))==3708,'keys')
        counter['proof_ids_on_deliveries']=len(distinct)
        if new:
            need(not wrong,'wrong on repaired')
            counter['old_864_now_impossible']=sum(k not in accepted for k in misses)
            counter['old_864_now_correct']=sum(k in accepted for k in misses)
            corrected.append(accepted)
        else:
            need(misses.keys()==wrong.keys(),'different misses')
            counter['matching_Desktop_rc1_keys']=len(misses)
            counter['ordered_Desktop_raw_hashes']=sha(b''.join(bytes.fromhex(misses[k]) for k in misses))
            counter['ordered_Carbon_log_hashes_in_Desktop_order_including_line_feed']=sha(b''.join(bytes.fromhex(wrong[k]) for k in misses))
        out[p]=dict(counter)
        status[new,hold]=states
    need(len(corrected)==2 and corrected[0]==corrected[1],'corrected decisions differ')
    transitions={'hold_'+str(flag):Counter(a+'->'+b for a,b in zip(status[False,flag],status[True,flag])) for flag in [True,False]}
    return dict(centroid=lp(z),records=out,transitions=transitions,lean_theorem_print_pairs=lean,
        embedded_Drive_pins=cnt,physical_inputs=len(idx),distinct_input_hashes=len({i['stored_sha256'] for i in idx}))

def lp(z):
    """Reconstruct the grid from literals only. Explicitly enumerate slice vertices."""
    import ast
    from itertools import product,combinations_with_replacement,islice
    def data(x):
        if isinstance(x,ast.Constant) and type(x.value) is int:return x.value
        if isinstance(x,(ast.Tuple,ast.List)):return tuple(data(a) for a in x.elts)
        if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='Fraction':
            return F(*(data(a) for a in x.args))
        if isinstance(x,ast.BinOp) and isinstance(x.op,ast.Pow):
            n,m=data(x.left),data(x.right);need(n==10 and 1<=m<=12,'exponent')
            return n**m
        raise ValueError(ast.dump(x))
    tree=ast.parse(z.read(next(n for n in z.namelist() if n.startswith('423_'))))
    fn=next(q for q in tree.body if getattr(q,'name','').startswith('build_independent_4410'))
    constants={q.targets[0].id:data(q.value) for q in fn.body
        if isinstance(q,ast.Assign) and isinstance(q.value,ast.List)}
    grid=[tuple(map(F,reversed(x))) for n in range(1,5)
        for x in combinations_with_replacement(range(3),n) if any(x)]
    grid.extend([tuple(t/sum(w) for t in w) for w in grid[:15]])
    grid.extend(constants['extra_raw'])
    for x in combinations_with_replacement(range(5),4):
        w=tuple(map(F,reversed(x)))
        if any(x) and w not in grid:grid.append(w)
        if len(grid)==90:break
    def boxes():
        for n,labels in [(3,'ivl_5'),(4,'ivl_4_choices')]:
            for q in islice(product(constants[labels],repeat=n),125 if n==3 else 50):
                for row in constants['regimes_5' if n==3 else 'regimes_4']:
                    yield q,row
        for a,b in constants['stress_boxes']:
            for row in constants['stress_params']:yield tuple(zip(a,b)),row
    @lru_cache(None)
    def vertices(m,t,l,h):
        # Choose all but one coordinate at endpoints, solve for the last.
        out=set()
        for v in product({l,h},repeat=m-1):
            val=m*t-sum(v)
            if l<=val<=h:
                for j in range(m):out.add(v[:j]+(val,)+v[j:])
        return tuple(out)
    def support(w,t,l,h):
        return max(sum(x*y for x,y in zip(v,w)) for v in vertices(len(w),t,l,h))
    log=find(z,'centroid_5285_cpp23_outputs.txt').decode().splitlines()
    need(len(log)==5285,'centroid size')
    nfix=ns=nbox=nfb=0
    for w,d,p in product(grid,constants['d_vals'],constants['rho_vals']):
        t=min(d,1);m=len(w)
        a=support(w,t,max(-1,t-p),min(1,t+p))
        strict=a<min(support(w,t,-1,1),support(w,d,d-p,d+p))
        wedge=0<d<1 and 1-d<p<1+d
        drops=set()
        if wedge:
            v=sorted(w,reverse=True)
            for i in range(1,m):
                if v[i-1]>v[i]:
                    b=i*(1-d+p)-m*p
                    drops.add((b>0)-(b<0))
        bits=[strict,wedge,-1 in drops,0 in drops,1 in drops]
        *flags,word0=log[nfix].split()
        need(list(map(int,flags))==bits and val64(word0)>=a*U and strict==(bits[2] and bits[4]),'fixed LP',nfix)
        nfix+=1;ns+=strict
    for q,(r,d,p) in boxes():
        t=min(d,r);l=max(-r,t-p);h=min(r,t+p)
        vs=vertices(len(q),t,l,h)
        ans=max(sum(max(x*u,x*v) for x,(u,v) in zip(vx,q)) for vx in vs)
        fb,left,right,bound=log[nfix+nbox].split()
        need(val64(bound)>=ans*U,'interval LP',nbox)
        if int(fb):nfb+=1
        else:
            pivot=len(q)*(t-l)//(h-l)
            need(int(left)<=pivot<=int(right),'interval pivot',nbox)
        nbox+=1
    need((nfix,nbox)==(4410,875),'grid')
    return dict(fixed_outward=nfix,strict_fixed=ns,interval_outward=nbox,interval_fallbacks=nfb)


def cohort(a,s,new):
    path='results/'+s+('_real_llm_bf16.json' if new else '_real_llm_eval.json')
    data=json.loads(a.read(path),parse_float=F)
    files=data['files'];summ=data['summary']
    pk,hkey,vkey=(('P_cold','cold_hSkip_pct','cold_kvSkip_pct') if new else
                  ('cold_pages','per_head_skip_pct','phys_gqa_kv_skip_pct'))
    dk='hbm_dense_fast_p50_ms' if new else 'hbm_dense_fast_bf16_p50_ms'
    vk='hbm_v72_4_p50_ms' if new else 'hbm_v72_3_v3_p50_ms'
    nt=Counter();shape={};tier={};ambiguous={}
    for f in files:
        k=f['file'];need(k not in shape,'duplicate')
        shape[k]=(f['T'],f['H_q'],f['H_kv'])
        tier[k]=tuple(f[d] for d in ('s0_instant','s1_cert','t2_esc','t3_esc'))
        need(sum(tier[k])==f['H_q'] and f['sound_violations']==0,'tier sum')
        need(f[pk]*128+(132 if new else 4)==f['T'],'cold count')
        for n,v in zip(('s0','s1','t2','t3'),tier[k]):nt[n]+=v
        if f['t2_esc']:ambiguous[k]=f['t2_esc']
        for lab,dim,pct in [('head','H_q',hkey),('physical','H_kv',vkey)]:
            pages=f[pk]*f[dim]
            rounded=round(f[pct]*pages/100)
            need(abs(100*rounded-pages*f[pct])<=pages*F(1,10000),'skip reconstruction')
            nt[lab+'_cold']+=pages;nt[lab+'_skip']+=rounded
            nt[lab+'_hot_local_pages']+=f[dim] if new else 0
            if lab=='physical':
                # Active-mask union followed by all-row CPU reads for a Tier 2 head.
                gqa,mod=divmod(f['H_q'],f['H_kv'])
                need(mod==0,'gqa')
                few=-((-f['t2_esc'])//gqa)
                many=min(f['H_kv'],f['t2_esc'])
                nt['physical_untouched_after_fallback_lo']+=max(0,rounded-many*f[pk])
                nt['physical_untouched_after_fallback_hi']+=min(rounded,(f['H_kv']-few)*f[pk])
    need(len(shape)==44 and sum(t[1] for t in shape.values())==626==summ['total_real_heads'],'size')
    need(nt['t3']==0,'t3')
    need(all(nt[k]==summ[j] for k,j in zip(('s0','s1','t2','t3'),
        ('s0_instant_heads','s1_active_fp32_heads','t2_fp64_escalated_heads','t3_cpu_kulisch_heads'))),'summary')
    def timing(rows):
        dense=sum(f[dk] for f in rows)
        test=sum(f[vk] for f in rows)
        return dict(file_count=len(rows),B_seq=sorted({f['B_seq'] for f in rows}),
                    files_beating_FastDense=sum(f[vk]<f[dk] for f in rows),
                    sum_of_file_medians_dense_ms=float(dense),
                    sum_of_file_medians_candidate_ms=float(test),
                    ratio_dense_over_candidate=round(float(dense/test),6))
    for name in ['head','physical']:
        nt[name+'_skip_pct_including_local_tail']=round(float(F(100*nt[name+'_skip'],nt[name+'_cold']+nt[name+'_hot_local_pages'])),6)
    return dict(totals=nt,tier2_by_file=ambiguous,digest=summ['cross_gpu_digest_hex'],
                possible_deliveries=[nt['s0']+nt['s1'],626],all_44_hbm=timing(files),
                seven_32K_hbm=timing([f for f in files if f['T']==32772])),shape,tier

def compare(c,old):
    out={}
    shape0=None
    for tag,a in [('V72.3',old),('V72.4',c)]:
        out[tag]={};tier0=None
        for s in ['jag','cth']:
            obj,shape,tier=cohort(a,s,a is c)
            need(shape0 is None or shape==shape0,'different file labels or shapes')
            need(tier0 is None or tier==tier0,'different tier counts')
            shape0=shape;tier0=tier
            if a is c:
                p='results/'+s
                obj['smollm8k_L15_NVMe_staging_speedup']=json.loads(a.read(p+'_offload_smollm8k_L15.json'))['nvme_qd8']['speedup']
                e=json.loads(a.read(p+'_32k_energy_summary.json'))
                obj['board_estimate_pct_from_shared_power']=round(100*(1-e['mean_v72_4_p50_ms']/e['mean_dense_p50_ms']),3)
            out[tag][s]=obj
    return out

if __name__=='__main__':
    need(len(sys.argv)==4,'expected Carbon, Cobalt, Desktop ZIPs')
    z,c,d=(archive(i) for i in range(3))
    rc=sub(sub(d,'rc2-Evidence.1.zip'),'rc2-resume.1.zip')
    old=sub(d,'Lantern_V72_3_RealKV_FasterThanDense_Lean4_2026-12-28.zip')
    checks=dict(Carbon=manifest(z),Cobalt=manifest(c),Desktop=manifest(d,'Lantern-Desktop-Exact-Referee.1/'),
                Cobalt_previous_in_Desktop=manifest(old),Cobalt_000012=manifest(c,'.astralis/lantern-v72-closure/000012/',False))
    report=dict(SHA256_Carbon_Cobalt_Desktop=PINS,manifest_entries=checks,
                carbon=carbon(z,rc,d),cobalt=compare(c,old),tolerance='1/10',Real_V72='HOLD')
    print(json.dumps(report,sort_keys=True,indent=2))
