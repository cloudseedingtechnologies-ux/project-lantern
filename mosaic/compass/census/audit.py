"""Independent ledger joins and cost accounting for a pinned Desktop release.
No imports or execution from the release. Run with the extracted root as argv[1].
Uses recorded physical grades. The separate numerical referee checks these.
"""
import csv, hashlib,json,lzma,sys
from pathlib import Path
from collections import Counter,defaultdict
root=Path(sys.argv[1])
R=root/'records'
def need(x,*detail):
    if not x:raise ValueError(detail)
def H(b):return hashlib.sha256(b).hexdigest()
def records(folder):
    meta=json.loads((folder/'receipt.json').read_bytes())
    for n,h in meta['files'].items():need(H((folder/n).read_bytes())==h,n,h)
    return [json.loads(z) for z in (folder/'streams.jsonl').read_bytes().splitlines()],meta
def read_rows(p):
    with lzma.open(p) as f:
        for line in f:yield json.loads(line)
def read_table(p):
    with (root/p).open() as f:return list(csv.DictReader(f))
def unpack(b):
    need(len(b)==20480 and not any(b[14336:]),'wire length / pad')
    for i in range(0,14336,7):
        t=int.from_bytes(b[i:i+7],'little')
        fields=tuple(((t>>(9*k))&511)-128 for k in range(6))
        need(not t>>54 and max(fields)<=128,i)
        yield fields
def census():
    hashes=set()
    addresses=set()
    distinct_q=set()
    counts={}
    stream_index={}
    for d in sorted(R.glob('f*')):
        group=d.name[1:]
        headers,receipt=records(d)
        led=read_rows(d/'ledger.jsonl.xz')
        count=Counter()
        with lzma.open(d/'wires.xz') as w:
            for head in headers:
                b=w.read(20480);h=H(b)
                need(h==head['raw'] and h not in hashes,group,h)
                hashes.add(h)
                length=head['planner']['horizon']
                need(1<=length<=544,group,h,'length')
                count['streams']+=1
                rows=list(unpack(b))
                if group=='breakwater':stream_index[head['id']]=(head,rows,{})
                for idx in range(1,length+1):
                    a=next(led)
                    x,y=a['q']
                    need(1<=abs(x)+abs(y)<=16 and a['index']==idx and a['id']==head['id'],a['id'],idx)
                    need((h,x,y) not in addresses,group,head['id'],x,y)
                    addresses.add((h,x,y));distinct_q.add((x,y))
                    need(a['truth'] in ('POSSIBLE','IMPOSSIBLE'),h,idx)
                    count[a['truth']]+=1
                    count['requests']+=1
                    if group=='breakwater':stream_index[head['id']][2][x,y]=a
            need(not w.read(1) and next(led,None) is None,group,'extra')
        need(receipt['calls']==count['requests'],group,receipt['calls'],count)
        counts[group]=dict(count)
    return dict(shards=counts,wire_digests=len(hashes),unique_wire_address=len(addresses),
        geometric_addresses=len(distinct_q),physical_rows=2048*len(hashes),
        feasible=sum(x.get('POSSIBLE',0) for x in counts.values()),impossible=sum(x.get('IMPOSSIBLE',0) for x in counts.values())),stream_index

def check_pairs(ix):
    doc=json.loads((root/'controls/pairs15.out').read_bytes())
    out=[]
    for pair in doc['pairs']:
        a,b=pair['ids']
        A,B=ix[a],ix[b]
        differences=Counter(tuple(t-s for s,t in zip(x,y)) for x,y in zip(A[1],B[1]))
        need(differences=={(0,)*6:1024,(0,-1,0,0,0,0):1024},a,b,differences)
        need(list(A[2])==list(B[2]) and len(A[2])==16,a,b)
        need(sum(A[2][q]['nearest']==B[2][q]['nearest'] for q in A[2])==15,a,b)
        flips={q for q in A[2] if A[2][q]['truth']!=B[2][q]['truth']}
        need(flips=={tuple(f['q']) for f in pair['flips']},a,b)
        for f in pair['flips']:
            q=tuple(f['q'])
            need(A[2][q]['nearest']==B[2][q]['nearest'] and f['same_words'],q)
            for side,name in zip(('left','right'),(a,b)):
                entry=ix[name][2][q]
                w=f[side]
                need(w['id']==name and w['words']==entry['nearest'] and w['verdict']==entry['truth'],q)
                lo,hi=w['gap']
                need(hi-lo==1 and (hi<0 if entry['truth']=='POSSIBLE' else lo>0),q)
            out.append(dict(streams=[a,b],q=q,words=A[2][q]['nearest'],
                            verdicts=[X[2][q]['truth'] for X in (A,B)]))
    need(len(out)==doc['flips_with_identical_words']==doc['verdict_flips']==3,out)
    return out

def join(ix):
    panel=read_table('controls/panel15.csv')
    P={}
    for a in panel:
        name=a['id']
        x,y=int(a['a']),int(a['b'])
        h,_,ledger=ix[name]
        l=ledger[x,y]
        need(a['wire']==h['raw'] and a['family']==h['family'] and int(a['index'])==l['index']
            and a['truth']==l['truth'] and a['nearest']==l['nearest'] and (name,x,y) not in P,a)
        P[name,x,y]=a
    need(len(P)==sum(len(t[2]) for t in ix.values())==384,'panel')
    prices={'Horner':91033,'Shore':39159,'Ripple':33251}
    methods={'z':['Horner'],'q':['Shore'],'rv':['Ripple'],'td':['Tide','Tide64'],'ha':['Harbor','Harbor64']}
    sources=[H((R/(p+'breakwater')/'receipt.json').read_bytes()) for p in ['f','z','q','rv']]
    result={}
    for p,methods_here in methods.items():
        folder=R/(p+'breakwater')
        headers,meta=records(folder)
        need([h['id'] for h in headers]==list(ix),p)
        need(([meta['parent']] if p=='z' else meta['sources'])==sources[:(1 if p=='z' else 2 if p in ('q','rv') else 4)],p)
        calls=list(read_rows(folder/'calls.jsonl.xz'))
        for method in methods_here:
            bank=method if method in prices else ('Ripple' if method.endswith('64') else 'Shore')
            setup={}
            answers={}
            for h in headers:
                name=h['id']
                need(h['raw']==ix[name][0]['raw'],name)
                if p=='z':
                    prep=h['horner']
                    setup[name]=(prep['prepare'],prep['reads'],prices[bank])
                else:
                    prep=h if p in ('q','rv') else h[bank]
                    need(prep['binding']['raw']==h['raw'] and prep['binding']['length']==len(ix[name][2]),h)
                    setup[name]=(prep['setup'],prep['reads'],prices[bank])
            for r in calls:
                k=(r['id'],*r['q'])
                a=P[k]
                t=r[bank]
                need(k not in answers and r['i']==int(a['index']),p,k)
                for field in ('y','w','cert','risk','mismatch','v'):
                    need(str(t[field])==a[method.lower()+'_'+field],p,k,field,t[field])
                if p=='ha':
                    need('/'.join(map(str,t['plan']))==a[method.lower()+'_plan'],k)
                y,w=t['y'],t['w']
                need(t['v']<=24576 and t['attempts']<=10 and t['visits']<=15 and t['mult']<=511 and t['width']<=1023,k)
                need(y in ['YES','IMPOSSIBLE','HOLD'] and len(w.split())==(4 if y=='YES' else 0),k)
                need(y=='HOLD' or ((y=='YES')==(a['truth']=='POSSIBLE')),k)
                need(t['cert']==int(y=='YES' and not t['risk']),k)
                mask=sum(1<<j for j,(s,u) in enumerate(zip(w.split(),a['nearest'].split())) if s!=u)
                need(mask==t['mismatch'] and mask&t['risk']==mask,k,mask,t['mismatch'],t['risk'])
                answers[k]=t
            need(answers.keys()==P.keys(),method)
            result[method]=(setup,answers)
    return result,P

def metrics(data,P):
    setup,A=data
    g=dict(setup=sum(t[0] for t in setup.values()),setup_bytes=sum(t[1] for t in setup.values()),
           init=sum(t[2] for t in setup.values()),query=sum(t['v'] for t in A.values()),
           query_bytes=sum(t['b'] for t in A.values()))
    g.update(cold=g['setup']+g['init']+g['query'],total_reads=g['setup_bytes']+g['query_bytes'],
           delivered=sum(t['y']=='YES' for t in A.values()),strict=sum(t['y']=='IMPOSSIBLE' for t in A.values()),
           hold=sum(t['y']=='HOLD' for t in A.values()),cert=sum(t['cert'] for t in A.values()),
           matches=sum(t['w']==P[k]['nearest'] for k,t in A.items()),
           withheld=dict(Counter(P[k]['truth'] for k,t in A.items() if t['y']=='HOLD')),
           peak=max(t['v'] for t in A.values()))
    return g

def contrast(a,b):
    A=a[1];B=b[1]
    x={k for k in A if A[k]['y']=='YES'}
    y={k for k in B if B[k]['y']=='YES'}
    u={k for k in A if A[k]['cert']}
    v={k for k in B if B[k]['cert']}
    return dict(shared_yes=len(x&y),lost_yes=len(x-y),gained_yes=len(y-x),
                changed_words=sum(A[k]['w']!=B[k]['w'] for k in x&y),
                lost_exclusions=sum(A[k]['y']=='IMPOSSIBLE' and B[k]['y']!='IMPOSSIBLE' for k in A),
                shared_proof=len(u&v),lost_proof=len(u-v),gained_proof=len(v-u))

def validate_tables(all_metrics):
    board={'total':'cold','credits':'query','read':'query_bytes','reads':'total_reads',
           'accurate':'delivered','proof':'cert','nearest':'matches','peak_v':'peak'}
    for folder,cols in [('board/totals',board),('tab15/results',{})]:
        methods=set()
        for r in read_table('tables/'+folder+'.csv'):
            m=r['method']
            if r['panel']!='breakwater' or m not in all_metrics:continue
            need(m not in methods,m,folder);methods.add(m)
            for field in r:
                key=cols.get(field,field)
                if key in all_metrics[m]:need(int(r[field])==all_metrics[m][key],m,field,r[field],all_metrics[m][key])
        need(methods==(set(all_metrics)-{'Horner'} if cols else {'Horner','Shore','Ripple'}),folder,methods)

def project(ix,X,P):
    # This rule was motivated by observed failures. It has no independent score.
    geo=[];small=[]
    info={}
    for name,(_,rows,_) in ix.items():
        mass=Counter()
        sums=defaultdict(lambda:[0]*4)
        for x,y,*vals in rows:
            mass[x,y]+=1
            for l,v in enumerate(vals):sums[x,y][l]+=v
        dimensions=sorted(len({r[j] for r in rows}) for j in [0,1])
        if len(mass)==1024 and set(mass.values())=={2} and dimensions==[4,257]:
            geo.append(name)
            peaks=[max(abs(v[j]) for v in sums.values()) for j in range(4)]
            info[name]=peaks
            if min(peaks)<=192:small.append(name)
    out={'strip_peaks':info,'scores':{}}
    for candidate,selected in [('geometry',geo),('geometry_and_peak',small)]:
        for base in ['Shore','Ripple']:
            def get(s):return X['Horner' if s in selected else base]
            mock=({s:get(s)[0][s] for s in ix},{k:get(k[0])[1][k] for k in P})
            out['scores'][candidate+'_'+base]=dict(horner_streams=selected,
                unpriced_selector_engine_only=metrics(mock,P),
                relative_to={m:contrast(X[m],mock) for m in ('Harbor','Harbor64')})
    return out

def main():
    c,ix=census()
    need(c['wire_digests']==399 and c['unique_wire_address']==67181==c['feasible']+c['impossible'],c)
    p=check_pairs(ix)
    X,P=join(ix)
    costs={m:metrics(t,P) for m,t in X.items()}
    validate_tables(costs)
    comparisons={a+'_to_'+b:contrast(X[a],X[b]) for a in ['Harbor','Harbor64'] for b in X if a!=b}
    profiles={}
    for a in ['Harbor','Harbor64','Horner']:
        profile=defaultdict(Counter)
        for k,t in X[a][1].items():
            r=profile[P[k]['family']]
            r['n']+=1
            r[t['y']]+=1
            r['proved']+=t['cert']
            if t['y']=='YES' and not t['cert']:
                r['unproved_different' if t['mismatch'] else 'unproved_same']+=1
        profiles[a]=profile
    cohorts={}
    for a in ['Harbor','Harbor64','Horner']:
        grouped=Counter((P[k]['family'],P[k]['truth'],'/'.join(str(x) for x in t.get('plan',[])))
                        for k,t in X[a][1].items() if t['y']=='HOLD')
        cohorts[a]={'|'.join(k):v for k,v in grouped.items()}
    print(json.dumps(dict(census=c,paired_controls=p,breakwater=costs,
                          cohort_holds=cohorts,profiles=profiles,comparisons=comparisons,
                          posthoc_projection=project(ix,X,P)),
                     sort_keys=True,indent=2))

if __name__=='__main__':main()
