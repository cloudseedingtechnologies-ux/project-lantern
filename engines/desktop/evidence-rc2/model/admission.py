"""Corroborate the new receipt envelope and recover physical priority inputs before summaries."""
import csv, hashlib, io, json, math, os, stat, struct, sys, zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'study'))
from arithmetic import F, bf, D, power, need, rn, word, packed
from observed import rows,sha
from center_audit import read, put, line, tabular
B5='8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
B4='b4d5127277217261455bc5f92a36a2a7b117e5e44a23188e1c6644c8e4e61749'
ADD='925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478'
A4='.astralis/lantern-v72-closure/000009/artifacts/'
A8='.astralis/lantern-v72-closure/000008/artifacts/'
A5='cpu_verify/'
AUD='blind_3708_exact_audit.json'
MODES=['FP64','FP32','BF16']
PREC=dict(zip(MODES,(53,24,8)))
def report(p,x):put(p,(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
def checked(b5):
    raw=b5.read_bytes()
    need(len(raw)==402652 and sha(raw)==B5,'Build 5 observational pin')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        need(len(names)==len(set(n.casefold() for n in names))==113,'unique members')
        for f in z.infolist():
            need(not PurePosixPath(f.filename).is_absolute() and all(x not in ('..','','.') for x in f.filename.split('/'))
                 and not stat.S_ISLNK(f.external_attr>>16) and not f.flag_bits&1,'path/type')
        need(sum(x.file_size for x in z.infolist())==1946683 and z.testzip() is None,'CRC and size')
        content={k:z.read(k) for k in names}
    hashes={k:sha(v) for k,v in content.items()}
    counts={}
    for k,v in content.items():
        if k.endswith('SHA256SUMS'):
            prefix=k[:-10]
            ls=v.decode('ascii').splitlines();need(all(s[64:66]=='  ' for s in ls),'manifest syntax')
            m={prefix+s[66:]:s[:64] for s in ls}
            need(len(ls)==len(m) and m=={n:d for n,d in hashes.items() if n.startswith(prefix) and n!=k},'manifest '+k)
            counts[k]=len(m)
    need(len(counts)==11 and counts['SHA256SUMS']==112,'manifest scope')
    prior=A8+'comparison_180_build1_vs_feature_e.jsonl'
    need(hashes[prior]==ADD and len(content[prior].splitlines())==180,'historical addendum')
    need(hashes['src/feature_e_build5_engine.hpp']=='4af53063dd77244cbdbc53d13ae0e073a899ba51360d9556b26a496e90b3d997','identified source')
    need(B4!=B5 and B4 not in set(hashes.values()),'unexpected original Build 4, review first')
    return content,dict(build5_observed_zip=B5,bytes=len(raw),size_expanded=sum(map(len,content.values())),
                         root_and_checkpoint_counts=counts,inventory=hashes,matched_prior_180_jsonl=ADD,
                         original_build4_requested=B4,original_build4_zip_present=False)

@lru_cache(maxsize=256)
def split_qk(q,k):
    # Archived products are short dyadics. Check that two exact words suffice and
    # the compensated sum loses no terms for the observed support.
    a=b=F(0)
    for j,x in q:
        t=x*bf(k[j]);need(rn(t)==t,'dot product')
        s=rn(a+t);r=a+t-s;need(rn(r)==r and rn(b+r)==b+r,'first residual')
        a,b=rn(s+(b+r)),s+(b+r)-rn(s+(b+r))
        need(rn(b)==b,'renormalization')
    return a,b

def grid(old):
    raw,labels,requests,fp,cap=read(old)
    p=old/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip'
    with zipfile.ZipFile(p) as z:ref=z.read(p.stem+'/frozen/reference.jsonl')
    need(sha(ref)=='6cf8dd7c20de2cdd284c026786bad28fa4aeb5109e71368c1c89fb8405697976','frozen A1')
    refs=list(map(json.loads,ref.splitlines()))
    baseline=(old/'reconciled/all-requests.csv').read_bytes()
    need(sha(baseline)=='5c61394c845888a3bb2164b5f63e484ece482cb22fa054159db9aa395a2ee9a0','rc1 categories')
    ledger=list(csv.DictReader(baseline.decode().splitlines()))
    bs=hashlib.sha256((618).to_bytes(4,'little'))
    cases={};groups={}
    for i in range(618):
        src,pack,qh,wire,rs,w=rows(raw,i)
        t=refs[i];sd=sha(src);axis=t['active_coordinate']
        need(t['query_fp32_sha256']==qh and t['stored_sha256']==sd,'ref input')
        bs.update(src)
        for j,r in enumerate(rs):
            a=ledger[6*i+j]
            need((a['index'],a['stored_sha256'],a['format'],a['fallback'],a['query_sha256'],a['wire_sha256'],a['rc1_raw'])==
                 (str(i),sd,MODES[j//2],str(1-j%2),qh,wire,sha(r)),'rc1 identity')
        kw=src[128:17024];vw=src[17024:]
        need(len(kw)==len(vw)==132*128,'stored extent')
        key=(src[:128],tuple(sorted((kw[j:j+128],vw[j:j+128]) for j in range(0,len(kw),128))))
        groups.setdefault(key,[]).append(i)
        # Use pairs of complete words as the family key. Never coalesce request indices.
        q=tuple((j,bf(x)) for j,x in enumerate(struct.unpack('<64H',src[:128])) if x&32767)
        ks=tuple(struct.iter_unpack('<64H',kw))
        dots=tuple(split_qk(q,k) for k in ks)
        need(max(dots)==max(dots,key=sum),'reference maximum')
        g=tuple(sum(max(dots))-sum(x) for x in dots)
        v=struct.unpack('<8448H',vw)
        need(all(not s for k,s in enumerate(v) if k%64!=axis),'inactive words')
        vals=tuple(map(bf,v[axis::64]))
        if i%103<64:
            need(g.count(0) in (1,2) and all(not x or 65535<x<=65536 for x in g)
                 and all(abs(x)==1 for x in vals),'max domain')
        else:
            need(g.count(0)==131 and 708<max(g)<=712 and all(not x for x,j in zip(vals,g) if j==0),'tail domain')
        cases[i]=dict(stored_sha256=sd,query_sha256=qh,wire_sha256=wire,
                      axis=axis,gaps=g,dots=dots,values=vals,ref=t)
    need(not raw.read(1) and bs.hexdigest()==cap['input_stream_sha256'],'full source')
    need(len(groups)==190 and len({r['stored_sha256'] for r in cases.values()})==570,'families')
    return cases,sorted(groups.values()),ledger

def priority(cases,content):
    focus={}
    for i in (28,29,30,31):
        item=cases[i];g=item['gaps']
        a=sorted(set(g));need(len(a)==3 and [g.count(t) for t in a]==[2,1,129],'priority groups')
        short=(65536-a[1])*D
        need(short==F(1,2 if i<30 else 256),'priority shortfall')
        focus[str(i)]=dict(stored=item['stored_sha256'],query=item['query_sha256'],wire=item['wire_sha256'],
                            near_gap=str(a[1]),short_q112=str(short),floor=int(a[1]*D),ceil=math.ceil(a[1]*D))
    for prefix,tag in [(A4,'checkpoint9'),(A5,'build5')]:
        selections=json.loads(content[prefix+AUD])['focus_fixtures']
        for i in (28,29,30,31):
            target=focus[str(i)]
            rec=selections.get(str(i))
            if rec is None:
                target[tag]={'status':'HOLD','reason':'absent from focus table'}
                continue
            need(rec['fixture_index']==i and all(rec[k]==cases[i][k] for k in ('stored_sha256','query_sha256','wire_sha256')),'focus digest')
            need(rec['gap_carry_count']==1 and int(rec['D_lo_u192_hex'],16)==2*D
                 and int(rec['D_hi_u192_hex'],16)==2*D+130,'priority carry')
            need(sorted(rec['distinct_gaps_float'])==[0,65536,65536],'lossy summary')
            target[tag]=dict(status='three summary hashes and Q112 totals agree',native_credit=False,
                             reported_float_gaps=rec['distinct_gaps_float'],modes=len(rec['modes']))
    return focus
