"""Readback, cost tables, protected identities and contrasts. No reader changes."""
import sys,statistics,gzip,math,json,csv,zlib,hashlib,time
from pathlib import Path
from collections import Counter,defaultdict
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import codec
from panel import obj,need,table,save
names=('primary','wide','zero','stress')
def h(b):return hashlib.sha256(b).hexdigest()
def read(f):return list(csv.DictReader(f.open()))
def metrics(L):
    v=sorted(L)
    return dict(n=len(v),sum=sum(v),p50=statistics.median(v),p95=v[math.ceil(len(v)*.95)-1],p99=v[math.ceil(len(v)*.99)-1],peak=max(v))
def add(rows,key):return sum(int(t[key]) for t in rows)
def run(E,out):
    out.mkdir(exist_ok=False)
    S={};B={};L=[];P=[];allrows=[];records=[];lat=[];ledgers={};G={}
    wires=set((K/'past/wires.sha').read_text().splitlines())
    checked=0
    for n in names:
        d=E/n
        R=read(d/'decisions.csv');A=read(d/'preparation.csv')
        t=read(d/'measurements.csv')
        Z=json.loads((d/'summary.json').read_text());S[n]=Z
        mat=json.loads((d/'codec-clock.json').read_text());B[n]=mat
        x=codec.decode((d/'ledger.msc').read_bytes(),(d/'ledger.pin').read_bytes())
        V={p['wire']:p for p in A};need(len(V)==len(A) and not (V.keys() & wires));wires.update(V)
        Q=set()
        lines=gzip.decompress((d/'proofs.jsonl.gz').read_bytes()).splitlines()
        for l,r,j in zip(lines,R,x,strict=True):
            w=r['wire'];key=w,int(r['a']),int(r['b']);need(key not in Q);Q.add(key)
            ev=json.loads(l)
            need(j['proof']==h(l)==r['proof'] and ev['source']==h((K/'lock.sha256').read_bytes()))
            need((j['wire'],j['a'],j['b'])==key==(ev['wire'],ev['a'],ev['b']))
            need(ev['packet']==V[w]['m_packet']==j['packet'] and j['policy']==ev['policy']=='Mosaic-1')
            for u in ['y','words','risk','v','reads','visits']:need(ev['reader'][u]==j[u] and str(j[u])==r['m_'+u])
            for u in ['truth','nearest']:need(ev['reference'][u]==r[u])
            need(r['m_y'] in ('HOLD',r['truth']) and (r['c_y']=='HOLD' or r['c_y']==r['m_y']))
            need(r['m_y']!='YES' or int(r['m_risk']) or r['m_words']==r['nearest'])
            if r['c_y']=='YES' and r['c_risk']=='0':need(r['m_risk']=='0' and r['m_words']==r['c_words'])
            allrows.append(j);checked+=1
        for p in A:
            need(len([q for q in Q if q[0]==p['wire']])==16)
        need(set(l['mode'] for l in t)=={'0','1'} and len(t)==34*len(A))
        L+=R;P+=A;lat+=t
    def describe(L,P):
        Y=dict(n=len(L),streams=len(P),answers=dict(Counter(z['m_y'] for z in L)),
            join=dict(Counter(r['c_y']+'>'+r['m_y'] for r in L)),
            route=dict(Counter(q['sub'] for q in P)),ties=add(L,'ties'),
            zeros=sum(int(r['zeros'])==4 for r in L),tiny=sum(int(r['zero_mag']) and r['truth']=='IMPOSSIBLE' for r in L),
            changed=sum(r['c_words']!=r['m_words'] and r['c_y']=='YES' for r in L),
            risk_resolved=sum(bool(int(r['c_risk'])) and r['m_risk']=='0' and r['c_y']=='YES' for r in L),
            merged=dict(terms=add(L,'terms'),evaluated=add(L,'factors'),dead=add(L,'cancelled'),
                cheaper=sum(int(r['m_v'])<int(r['direct_v']) for r in L),dearer=sum(int(r['m_v'])>int(r['direct_v']) for r in L)))
        for p in ('m','c','direct','bare'):
            u=p+'_'
            D=Y[p]=dict(yes=sum(z[u+'y']=='YES' for z in L),
                signed=sum(z[u+'y']=='YES' and z[u+'risk']=='0' for z in L),
                impossible=sum(z[u+'y']=='IMPOSSIBLE' for z in L),
                holds=sum(z[u+'y']=='HOLD' for z in L),
                **{k:metrics(int(z[u+k]) for z in L) for k in ('v','reads','visits','mul','width')})
            U=u if p in ('c','m') else 'm_'
            D.update({k:add(P,U+k) for k in ('setup','bank','prep_reads','packet_bytes')})
            D.update(cold=D['bank']+D['setup']+D['v']['sum'],total_bytes=D['prep_reads']+D['reads']['sum'])
        return Y
    for n in names:
        G[n]=describe(read(E/n/'decisions.csv'),read(E/n/'preparation.csv'))
    G['all']=describe(L,P)
    for n in ('MSW1','MSC1','Compass'):
        G['route_'+n]=describe([x for x in L if x['route']==n],[x for x in P if x['sub']==n])
    family=defaultdict(list)
    for r in L:family[r['family']].append(r)
    for n,R in family.items():G['family_'+n]=describe(R,[x for x in P if x['family']==n])
    rec=[r for r in L if r['c_y']=='HOLD' and r['m_y']!='HOLD']
    if rec:table(out/'Mosaic_Recovered.csv',rec)
    ids=defaultdict(list)
    for r in L:
        if r['family']=='edge':ids[int(r['id'][2:])//2,r['a'],r['b'],r['nearest']].append(r)
    edges=[g for g in ids.values() if len({r['truth'] for r in g})==2]
    if edges:table(out/'contrasts.csv',[z for g in edges for z in g])
    save(out/'totals.json',dict(groups=G,verified=checked,edge_pairs=len(edges),budget_checks=sum(v['controls'] for v in S.values()),
        streams_faster=sum(add([z for z in L if z['wire']==a['wire']],'m_v')+int(a['m_setup'])+int(a['m_bank'])<
                      add([z for z in L if z['wire']==a['wire']],'c_v')+int(a['c_setup'])+int(a['c_bank']) for a in P),
        sizes={k:sum(x['codec']['sizes'][k] for x in S.values()) for k in codec.METHODS},
        proofs=sum(x['proof_gz_bytes'] for x in S.values()),
        packet_peak=max(int(v['m_packet_bytes']) for v in P)))
    clocks={}
    for n,modes in [('all',lat)]+[(n,read(E/n/'measurements.csv')) for n in names]:
        clocks[n]={}
        for mode in ('0','1'):
            z=[int(r['ns']) for r in modes if r['mode']==mode and r['slot']!='-1']
            prep=[int(r['ns']) for r in modes if r['mode']==mode and r['slot']=='-1']
            clocks[n][mode]=dict(query=metrics(z),setup=metrics(prep),paired_service_ns=sum(z)+sum(prep))
    clocks['codec_ms']={k:sum(v['commit_median_ns']+sum(v['median_ns'][k].values()) for v in B.values())/1e6 for k in codec.METHODS}
    save(out/'observed.json',clocks)
    # Optional additional archive check using distinct previous calls only.
    seen={};hist=[]
    with gzip.open(E/'legacy/legacy.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            key=r['wire'],r['a'],r['b']
            if key in seen:
                need((r['y'],r['words'])==seen[key]);continue
            seen[key]=(r['y'],r['words'])
            hist.append(dict(policy='Mosaic-1',proof=h(obj(r)),
                **{k:r[k] for k in ['wire','y','words','packet']},
                **{k:int(r[k]) for k in ['a','b','v','reads','visits','risk']}))
    need(len(hist)==5248)
    pin=codec.commit(hist);b=codec.encode(hist)
    need(codec.decode(b,pin)==hist)
    save(out/'past-codec.json',dict(distinct=len(hist),bytes=len(b)+32,expected=pin.hex(),archive=h(b)))
    (out/'past.msc').write_bytes(b)
    print('OK',len(hist),len(allrows),len(rec),len(edges),G['all']['join'])
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))

