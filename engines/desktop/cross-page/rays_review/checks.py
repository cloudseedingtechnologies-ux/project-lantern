"""Handmade reader tests, without any panel, seed, draw or stored event."""
import sys,json
from pathlib import Path
from collections import Counter
from hashlib import sha256
from copy import deepcopy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from public import ROOT,audit,p,r,c,x,bank,need,masked,seven,large,tree_for,call

A=audit.A

def sequence(t,tree,buf,q,z):
    f=audit.Front(t,tree,buf,q,audit.CAP)
    f.log=[]
    f.route()
    prefix=f.paid
    if f.bank and f.redirect is not None:
        f.bank_sequence()
        count,paid,log=f.count,f.paid,f.log
        peak,mult=f.peak,f.mult
        need(f.trace==z['trace'],'bank sequence')
    else:
        virtual,_=f.body(len(z['virtual']))
        m=A.sequence('Early',virtual,buf,q,record=True)
        paid=prefix+m.paid
        log=f.log+[(a+prefix,k,n+f.traffic,g,s)for a,k,n,g,s in m.log]
        count={k:f.count[k]+m.count[k] for k in f.count}
        peak,mult=max(m.peak,f.peak),m.mult
        need([dict(g,cost=g['cost']+prefix)for g in m.trace]==z['trace'],'inner sequence')
    need((paid,count,peak,mult)==(z['credits'],z['units'],z['peak'],z['mult']),'cross-check')
    return prefix,log

def broken(t,tree,buf,q,z,cap):
    cases=0
    for label in ('virtual','visits','redirect','credits','rom_bytes','units','peak','mult','denied',
                  'status','outcome','words','reason','attempts','negative','cost','vote','box','decision'):
        w=deepcopy(z)
        if label in ('cost','vote','box','decision'):
            if not w['trace']:continue
            stage=w['trace'][-1]
            if label=='cost':stage['cost']+=1
            if label=='vote':stage['words']=(1,)
            if label=='box':
                a,b=stage['box'][0]
                stage['box'][0]=(a,b+1)
            if label=='decision':stage['ok']=not stage['ok']
        elif label in ('virtual','visits'):w[label].append(1)
        elif label=='redirect':w[label]=-1
        elif label=='words':w[label]=(0,)
        elif label=='units':w[label]['Add']+=1
        elif label in ('denied','status','reason','outcome','negative'):w[label]='bad'
        else:w[label]+=1
        try:
            audit.verify(t,tree,buf,q,w,cap=cap)
        except ValueError:
            cases+=1
        else:
            raise ValueError('missed mutation '+label)
    return cases

def cuts(t,tree,buf,q,z,stats,denials,targets=False):
    prefix,log=sequence(t,tree,buf,q,z)
    budget=z['credits']
    caps=set(range(prefix+1))
    caps.update((budget-1,budget-2))
    for g in z['trace']:
        caps.update((g['cost']-1,g['cost'],g['cost']+1))
    for k,fee in audit.G.TARIFF.items():
        hits=[d for d,op,rom,gates,n in log if op==k]
        if hits:caps.update((hits[0],hits[-1]+fee-1))
    last=(0,0)
    for d,op,rom,gates,n in log:
        if (gates,n)!=last:caps.update((d-1,d))
        last=gates,n
    exact=call(t,tree,buf,q,budget)
    need(exact==z,'exact-budget replay')
    audit.verify(t,tree,buf,q,exact,budget)
    stats['exact_caps']+=1
    for h in sorted(k for k in caps if 0<=k<budget):
        observed=call(t,tree,buf,q,h)
        need(observed['denied'] is not None,'expected denial')
        audit.verify(t,tree,buf,q,observed,h)
        stats['budget_holds']+=1
        denials[observed['denied']]+=1
        if h in (0,prefix-1,prefix,budget-1):
            event=call(t,tree,buf,q,h,False)
            audit.verify(t,tree,buf,q,event,h,False)
            stats['timing']+=1
        if targets and h==prefix:
            stats['mutations']+=broken(t,tree,buf,q,observed,h)
    u=call(t,tree,buf,q,budget,False)
    audit.verify(t,tree,buf,q,u,budget,False)
    stats['timing']+=1
    if targets:
        stats['mutations']+=broken(t,tree,buf,q,z,budget)

def boundary(tree):
    # Synthetic decoder-only case. Its first coordinate encloses the exact
    # 10/11-quantum inclusive boundary. It is not a physical seal claim.
    d=2048*audit.Q
    p=130
    m=(10*d)//(11*A.C*(1<<p))
    value=(d>>261)|(m<<100)|(p<<500)
    return tree[:7680]+value.to_bytes(64,'little')+tree[7744:]

def run():
    buf=bank.make()
    totals,denials,results=Counter(),Counter(),Counter()
    profiles={}
    maxima={t:Counter()for t in audit.TAGS}
    cells=set()
    for label,rows in [('strict',masked()),('tiny',masked(14,1)),('yes',masked(13,4)),
           ('relift',p.pad(p.mixed(True),False)),('seven',seven()),('large',large()),
           ('zero',p.pad([])),('direct',p.pad(p.lattice(),False)),
           ('stride',p.pad(p.lattice())),('dense',p.pad(((i%257-128,i//257-128,1,1,0,0)
                                                       for i in range(450)),False))]:
        profiles[label]={}
        for t in audit.TAGS:
            tree,info=tree_for(t,rows,buf)
            stages=Counter()
            tested=set()
            labels=tuple(tree[73:73+tree[72]]) if tree[0]==3 else ()
            queries=[(1,0),(0,1),(1,1),(-1,-1),(5,3),(-2,0)]
            if label=='seven':
                need(len(labels)==7,'seven labels')
                hits=[q for q in audit.G.QUERIES if audit.G.DINDEX[q] in labels]
                need(len(hits)==126,'query coverage')
                queries=hits+[(5,3),(2,-1)]
            for q in queries:
                if q in tested:continue
                tested.add(q)
                z=call(t,tree,buf,q)
                audit.verify(t,tree,buf,q,z)
                stats=maxima[t]
                for k in ('credits','mult','peak','attempts','rom_bytes'):
                    stats[k]=max(stats[k],z[k])
                stats['visits']=max(stats['visits'],len(z['visits']))
                stats['virtual']=max(stats['virtual'],len(z['virtual']))
                stages[z['reason']]+=1
                results[z['outcome']+'/'+z['reason']]+=1
                totals['full']+=1
                totals['gates']+=len(z['trace'])
                if z['redirect'] is not None:
                    totals['redirects']+=1
                    if label=='seven' and t=='RayBank':
                        cells.add(z['redirect'])
                target=((label in ('strict','tiny','relift') and q==(1,0)) or
                        (label=='large' and q==(1,1)) or
                        (label=='seven' and q in ((-10,-5),(5,3))) or
                        (label in ('zero','stride','dense') and q==(1,0)))
                if target:
                    audit.verify(t,tree,buf,q,json.loads(json.dumps(z)))
                    cuts(t,tree,buf,q,z,totals,denials,label in ('strict','seven'))
                if label=='large' and q==(1,1) and t!='RayBank':
                    need(z['visits']==[1,*range(16,24),*range(26,32)] and
                         z['negative']['tiny'],'eight-slot reader')
            profiles[label][t]=dict(mode=tree[0],labels=labels,stages=stages,
                                     factors=info['factors_alt'],entries=info.get('entries',0))
            if t=='RayBank' and label=='strict':
                fake=boundary(tree)
                event=call(t,fake,buf,(1,0))
                need(event['reason']=='box' and event['outcome']=='HOLD' and
                     not event['negative']['impossible'],'boundary hold')
                audit.verify(t,fake,buf,(1,0),event)
                cuts(t,fake,buf,(1,0),event,totals,denials)
                totals['decoder_only']+=1
    need(cells==set(range(126)),'last bank slot')
    need(profiles['relift']['Relift']['factors']>profiles['relift']['Project']['factors'],'actual relift')
    need(set(denials)==set(audit.G.TARIFF)-{'isqrt'},'denial coverage')
    need(all(k in results for k in ('YES/bank','IMPOSSIBLE/tiny','IMPOSSIBLE/strict','YES/dense22')),'branches')
    how=sorted([audit.multiplicity(i)for i in range(160)],reverse=True)
    need(sum(how)==544 and sum(how[:7])==126,'alphabet')
    paths=['rays/'+p+'.py' for p in ('bank','kernel','extension')]
    paths+=['stride/receiver.py','stride/numeric.py','stride_review/audit.py','stride_review/prefix.py',
            'oblique_review/audit.py','plane_math/audit.py','weave_review/public.py','stride_review/checks.py',
            'weave/basis.py','weave/sealer.py','oblique/candidate.py','study/fast.py','input/old/meter.py']
    return dict(totals=totals,denials=denials,profiles=profiles,observed=maxima,
                outcomes=results,covered_bank_indices=len(cells),table_sha256=sha256(buf).hexdigest(),
                ceilings={t:audit.ceilings(t)for t in audit.TAGS},
                inputs={p:sha256((ROOT/p).read_bytes()).hexdigest()for p in paths})

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
