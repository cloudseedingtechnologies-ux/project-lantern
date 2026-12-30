"""Second physical reading with the generator author's independent rational verifier.
The scorer does not import any candidate reader or the first numerical reference.
"""
import csv,sys,json,struct,hashlib
from pathlib import Path
from fractions import Fraction as F
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
TRIAL=HERE.parent/'scalar_trial'
sys.path[:0]=[str(TRIAL),str(HERE)]
import verify as v,agreement,export
def need(x,why):
    if not x:raise ValueError(why)
def normalized(text):
    out=[]
    for k in text.split():
        w=int(k,16);e=(w>>7)&255
        need(0<=w<65536 and e!=255,'nonfinite')
        y=(128*int(e>0)+(w&127))*F(2)**(max(1,e)-134)
        out.append(-y if w>=32768 else y)
    return out
def interval(m):
    if not m:return None
    u,w=m;x=10**70
    return [int(u*x//1),int(-(-w*x//1)),x]
def audit(src,res):
    need(__debug__,'assertions')
    need(v.__file__==str(TRIAL/'verify.py'),'independent')
    for item in (TRIAL/'SHA256SUMS').read_text().splitlines():
        need(hashlib.sha256((TRIAL/item[66:]).read_bytes()).hexdigest()==item[:64],'trial source')
    v.check_nearest()
    with(res/'ledger.csv').open()as f:rows=list(csv.DictReader(f))
    index={(x['name'],int(x['q']),x['method']):x for x in rows}
    methods=sorted({r['method']for r in rows})
    need(len(index)==len(rows)==256*18 and len(methods)==18,'coverage')
    snapshot=defaultdict(set)
    stats=Counter();checks=[];notes={};deltas=Counter();peaks=defaultdict(F)
    for stream,formed in zip(export.read(src),v.generate(agreement.seed()),strict=True):
        need(stream==formed,'input')
        panel,name,family,m,raw,qs,reuse=stream
        need(panel=='trial' and reuse==4 and len(qs)==len(set(qs))==4,'scope')
        bins={};physical=list(struct.iter_unpack('<5h',raw))
        for k,*signals in physical:
            need(all(-128<=x<=128 and x%(1<<(7-m))==0 for x in [k,*signals]),'tick')
            vec=bins.setdefault(k,[0]*5)
            for j,t in enumerate([1,*signals]):vec[j]+=t
        digest=hashlib.sha256(raw).hexdigest()
        identity=hashlib.sha256(b''.join(struct.pack('<5h',*u)for u in sorted(physical))).hexdigest()
        for q in qs:
            truth,ties,rounded,margin=v.assess(bins,q)
            lohi=list(v.ratios(bins,q))
            norm=[v.squares(l,h)for l,h in lohi]
            base=sum(a for a,b in norm)
            stats[truth]+=1;stats['ties']+=ties
            entry=dict(name=name,raw=digest,multiset=identity,q=q,status=truth,ties=ties,optimal_margin=interval(margin))
            checks.append(entry)
            for t in methods:
                r=index.pop((name,q,t))
                need(r['raw']==digest and r['panel']==panel and m==int(r['m']),'identity')
                need(normalized(r['nearest'])==rounded,'nearest')
                need(r['feasible']==('IMPOSSIBLE'if truth=='outside'else'POSSIBLE'),'contradiction')
                vote=r['result'];z=normalized(r['words'])
                if vote=='YES':
                    need(len(z)==4 and truth!='outside','result')
                    hi=100*sum(v.squares(l-c,h-c)[1]for (l,h),c in zip(lohi,z))
                    need(hi<=base,'bad actual')
                    if base:peaks[t]=max(peaks[t],hi/base)
                    stats['delivered']+=1
                else:
                    need(not z and (vote=='HOLD'or vote=='IMPOSSIBLE'and truth=='outside'),'exclusion')
                    stats[vote]+=1
                if family=='permutations':
                    inv=(r['result'],r['words'],r['credits'],r['tree'],r['reason'])
                    snapshot[t,identity,q].add(inv)
            if name in ('scalar40','scalar41') and q==1:
                target='within'if name=='scalar40'else'outside'
                need(truth==target and max(map(abs,margin))<F(1,10**20),'edge')
                notes[name]=entry
    for (t,identity,q),cases in snapshot.items():
        deltas[t]+=int(len(cases)>1)
    need(not index and len(checks)==256 and len(snapshot)==8*18,'exhaust')
    return dict(status='PASS',measures=stats,distinct_permutation_groups=len(snapshot)//18,
       methods=methods,changed_by_order=deltas,decisive_pair=notes,requests=checks,
       upper_ratio_100_squared={k:[v.numerator,v.denominator]for k,v in peaks.items()})
if __name__=='__main__':print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
