"""Run selected panel from one pinned seed. Outputs are new files only."""
import csv,gzip,hashlib,json,sys,time
from pathlib import Path
from collections import Counter,defaultdict
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import mosaic as M,judge as J,codec,fresh,widefresh,zero
need=J.need;ns=time.perf_counter_ns
def obj(d):return json.dumps(d,sort_keys=True,separators=(',',':')).encode()
def save(p,d):p.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')
def table(p,ls):
    with p.open('x',newline='') as t:
        w=csv.DictWriter(t,fieldnames=list(ls[0]),lineterminator='\n')
        w.writeheader();w.writerows(ls)
def decode(w,p):
    # reconstruct C+B in physical coordinates and check every entry
    wire=Counter()
    for x,y,*v in J.parse(w):
        for j,c in enumerate([1]+v):wire[x,y,j]+=c
    body,d,flags,total=M.unpack_plan(p)
    ax,shifts,ids,Q=M.F.parse(body)
    out=Counter()
    for l,(k,e) in enumerate(shifts):
        for i in range(256):
            x,y=(k,i+e-128)[::1-2*ax]
            for j in range(5):out[x,y,j]+=Q[ids[5*l+j]][i]
    for x,y,*Z in d:
        for j,c in enumerate(Z):out[x,y,j]+=c
    need(wire==out)
    for i,m in enumerate(flags):
        for j,t in enumerate(total):
            if m>>j&1:
                cols=Counter()
                for x,y,*v in J.parse(w):
                    key=(x,y) if i==0 else (x,y)[i-1]
                    cols[key]+=2048*v[j]-t
                need(not any(cols.values()))
    return len(d),len(Q)
def readpanel(name,seed):
    return {'primary':fresh.cases,'stress':fresh.extra,'wide':widefresh.cases,'zero':zero.cases}[name](seed)
def run(name,seed,dest):
    dest.mkdir(parents=True,exist_ok=False)
    M.configure();M.F.audit_bank()
    past=set((K/'past/wires.sha').read_text().splitlines())
    issue=[];pred=[];entries=[];meta=[];timing=[];trans=Counter();out=[];caps=0
    lock=M.sha((K/'lock.sha256').read_bytes())
    cases=list(readpanel(name,seed))
    need(len(cases)=={'primary':48,'wide':24,'stress':8,'zero':8}[name])
    for serial,(sid,f,w,qs) in enumerate(cases):
        need(len(set(qs))==len(qs)==16 and M.sha(w) not in past);past.add(M.sha(w))
        rows=J.parse(w);states={};prep={}
        order=[0,1] if serial%2==0 else [1,0]
        for mode in order:
            st=ns();states[mode],prep[mode]=M.build(w,bool(mode));cost=ns()-st
            timing.append(dict(id=sid,mode=mode,slot=-1,ns=cost))
        sp,cp=prep[0],prep[1];kind,p=states[0]
        count,profiles=decode(w,p) if kind=='Mosaic' else (0,0)
        meta.append(dict(id=sid,family=f,wire=M.sha(w),sub=p[:4].decode() if kind=='Mosaic' else kind,terms=count,profiles=profiles,
            **{prefix+k:t for prefix,stats in [('m_',sp),('c_',cp)] for k,t in stats.items() if k!='wire'}))
        for i,(a,b) in enumerate(qs):
            ans={}
            for mode in (order if i%2==0 else order[::-1]):
                start=ns();ans[mode]=M.query(states[mode],a,b);cost=ns()-start
                timing.append(dict(id=sid,mode=mode,slot=i,ns=cost))
            x,c=ans[0],ans[1]
            for r in (x,c):
                need(r['visits']<=15 and r['width']<=1023 and r['mul']<=511 and r['v']<=24576 and r.get('attempts',1)<=10)
            if i==0 and kind=='Mosaic':
                for cap in [x['v'],x['v']-1,0]:
                    alt=M.query(states[0],a,b,cap)
                    need(alt['v']<=cap and (alt==x if cap==x['v'] else alt['y']=='HOLD' and alt['words']==''))
                    caps+=1
            if kind=='Mosaic':
                straight=M.ask(p,a,b,merge=False)
                untag=M.ask(p,a,b,witness=False)
            else:straight=untag=x
            truth=J.evaluate(rows,a,b,[x,c,straight,untag])
            key=dict(id=sid,family=f,index=i,wire=sp['wire'],a=a,b=b)
            if c['y']!='HOLD' and c['y']!=x['y']:issue.append([sid,i,'lost'])
            trans[c['y']+'>'+x['y']]+=1
            # A reference to the exact replay record, including proof bounds and query tariff.
            ev=dict(**key,policy='Mosaic-1',packet=sp['packet'],source=lock,route=kind,
                    reader=x,reference=truth)
            proof=M.sha(obj(ev));out.append(obj(ev))
            pred.append(dict(policy='Mosaic-1',wire=sp['wire'],a=a,b=b,packet=sp['packet'],proof=proof,
                             **{k:x[k] for k in ['y','words','risk','v','reads','visits']}))
            entries.append(dict(**key,route=meta[-1]['sub'],truth=truth['truth'],nearest=truth['nearest'],ties=truth['ties'],
                zeros=truth['zero_lanes'],zero_mag=truth['all_zero_magnitude'],proof=proof,
                **{pr+k:z[k] for pr,z in [('m_',x),('c_',c),('direct_',straight),('bare_',untag)]
                   for k in ['y','words','risk','v','reads','visits','width','mul']},
                terms=count,factors=x.get('factors',0),cancelled=x.get('cancelled',0)))
        print(name,sid,f,meta[-1]['sub'],dict(trans),flush=True)
    table(dest/'measurements.csv',timing);table(dest/'decisions.csv',entries);table(dest/'preparation.csv',meta)
    body=b'\n'.join(out)+b'\n'
    with open(dest/'proofs.jsonl.gz','xb') as z:
        with gzip.GzipFile(fileobj=z,filename='',mode='wb',mtime=0) as f:f.write(body)
    archive,data=codec.run(pred);save(dest/'codec-clock.json',data.pop('timing'))
    (dest/'ledger.msc').write_bytes(archive);(dest/'ledger.pin').write_bytes(bytes.fromhex(data['expected']))
    roundtrip=codec.decode((dest/'ledger.msc').read_bytes(),bytes.fromhex(data['expected']))
    need(roundtrip==pred and all(r['proof']==M.sha(t) for r,t in zip(roundtrip,out,strict=True)))
    def profile(pr):
        return dict(states=dict(Counter(e[pr+'y'] for e in entries)),signed=sum(e[pr+'y']=='YES' and not e[pr+'risk'] for e in entries),
            credits=sum(e[pr+'v'] for e in entries),read=sum(e[pr+'reads'] for e in entries),
            peaks={k:max(e[pr+k] for e in entries) for k in ['v','width','mul','visits']})
    def bills(pr):
        z={k:sum(t[pr+k] for t in meta) for k in ['setup','bank','packet_bytes','prep_reads']}
        pp=profile(pr)
        return dict(**z,cold=z['bank']+z['setup']+pp['credits'],cold_read=z['prep_reads']+pp['read'])
    settled=[r for r in entries if r['m_y']=='YES' and r['c_y']=='YES']
    summary=dict(panel=name,n=len(entries),streams=len(cases),controls=caps,transitions=dict(trans),
        issues=issue,changed_words=sum(r['m_words']!=r['c_words'] for r in settled),
        lost_proofs=sum(not r['c_risk'] and (r['m_risk']!=0 or r['m_words']!=r['c_words']) for r in settled),
        reference=dict(Counter(t['truth'] for t in entries)),ties=sum(t['ties'] for t in entries),
        strict_zero_target=sum(t['zeros']==4 for t in entries),
        tiny=sum(t['zero_mag'] and t['truth']=='IMPOSSIBLE' for t in entries),
        routing=dict(Counter(t['sub'] for t in meta)),costs={pr:bills(pr+'_') for pr in ['m','c']},
        outcomes={pr:profile(pr+'_') for pr in ['m','c','direct','bare']},
        codec=data,proof_bytes=len(body),proof_gz_bytes=(dest/'proofs.jsonl.gz').stat().st_size)
    save(dest/'summary.json',summary)
    need(not issue and not summary['lost_proofs'])
if __name__=='__main__':run(sys.argv[1],sys.argv[2],Path(sys.argv[3]))

