"""Canonical raw-row audit for the compact branch. No solver code imported."""
from pathlib import Path
from functools import cache
from math import factorial
import collections,json,sys,struct
sys.path.insert(0,str(Path(__file__).resolve().parent))
import proofs_v24 as p
from proofs_v24 import c,cf,need,code,dot,core,statistics,K,Q,up,norm2,slack

@cache
def hot_q(x):
    d=factorial(30)*256**30
    return (Q*sum(x**j*(d//(factorial(j)*256**j)) for j in range(31)))//d

HOT_ERR=2-(-6*Q//min(p.tilt(t) for t in range(-64,65)))
def parse(path):
    rows={}
    for line in path.read_bytes().splitlines(keepends=True):
        r=json.loads(line,object_pairs_hook=c.unique_object)
        k=c.key_of(dict(r,old='',old_pass=False,new=r['z'],route='compact'))
        need(k not in rows,'duplicate')
        need(all(type(r[x]) is int for x in ('degree','k','cap','c0','c2','D','rho','hot','m','slack')),'typed integers')
        need(type(r['direction']) is list and all(type(x) is int for x in r['direction']),'direction')
        need(r['degree'] in range(1,4) and r['k'] in (0,2,8,32,128,512),'schedule')
        need(len(r['per_degree'])==3 and all(type(x) is int and x in (0,1) for x in r['per_degree']),'ladder')
        need(r['degree']==next((i for i,x in enumerate(r['per_degree'],1) if x),3),'first reported degree')
        need(r['accept']==bool(max(r['per_degree'])),'reported acceptance')
        rows[k]=r,c.sha(line)
    return rows

def audit(v22,path,coeffpath,dest):
    need(not dest.exists(),'fresh folder required')
    jobs,ref,_=c.prior(v22)
    jobs.update(c.fresh()[0])
    evidence=parse(path)
    need(jobs.keys()==evidence.keys(),'full identity join')
    powers=cf.exp_grid()
    error=p.grid(powers)
    coeff=json.loads(coeffpath.read_bytes(),object_pairs_hook=c.unique_object)
    margins={}
    prev=None
    counts={}
    peak={}
    stats={}
    out=[]
    groups=0
    for k,job in jobs.items():
        r,h=evidence[k]
        need(tuple(r['direction'])==job[1],'bound direction')
        g=k[-1]
        if k[:-1]!=prev:
            data=core(k,job)
            n_hot=2 if k[0]=='two_cell' else 0
            hot=data[:n_hot]
            cold=data[n_hot:]
            need(all(wt==p.tilt(t) for t,_,wt,_ in cold) and all(wt==256*p.tilt(t) for t,_,wt,_ in hot),'multiplicities')
            m,U,cap=statistics(cold)
            extra=HOT_ERR*sum(w for t,z,w,v in hot)
            prev=k[:-1]
            same=job
            groups+=1
        need(same==job and (m,cap,n_hot)==(r['m'],r['cap'],r['hot']),'direct compact scatter and mass')
        ix=f"{r['degree']},{g},{r['k']}"
        terms=coeff[ix]
        c0,c2=r['c0'],r['c2']
        need(len(terms)==r['degree']+1 and all(type(x) is int for x in terms) and min(c0,c2)>=0,'envelope')
        if ix in margins:
            need(margins[ix][:2]==[c0,c2],'one envelope per coefficient')
        else:
            gaps=[]
            for z in range(-16,17):
                q=sum(t*z**j for j,t in enumerate(terms))
                need(0<q<4*Q,'positive polynomial')
                gaps.extend(c0+c2*z*z-error(g,t,z,q) for t in range(-64,65))
            need(min(gaps)>=0,'full domain envelope')
            margins[ix]=[c0,c2,min(gaps)]
        D,N,rawrho=p.recompute(cold,terms,c0,c2,g,error)
        correction=sum(w*c2*c2*z*z*(256-z*z) for _,z,w,v in cold)
        need(correction>=0 and rawrho+correction==r['rho'],'quadratic envelope charge')
        rho=rawrho+correction
        for t,z,wt,v in hot:
            q=hot_q(g*z)
            need(0<q and error(g,t,z,q)<=HOT_ERR,'hot tilt')
            D+=wt*q
            for j,x in enumerate(v):N[j]+=wt*q*x
        need(D==r['D'] and D>0,'raw mass')
        wire=struct.pack('>64H',*(c.bf16_rational(v,16*D) for v in N))
        need(wire==c.vector(r['z']),'direct BF16 answer')
        Z=cf.from_bf16(wire)
        room=slack(m,U,cap,D,N,rho,wire)
        charge=extra*m*(128*K+up(1760**2*norm2(Z)))
        proof=(room>=charge and D>extra and (D-extra)**2>m*rho)
        need(room-charge==r['slack'] and proof==r['accept'],'slack and vote')
        accurate,lo,hi=cf.evaluate(cf.stream(k,job),Z,powers)
        need(accurate or not proof,'false positive')
        labels=['all',k[0],'historical' if k in ref else 'fresh']
        if k in ref and ref[k][3]==-1:labels.append('prior_miss')
        for label in labels:
            a=counts.setdefault(label,collections.Counter())
            a['rows']+=1
            a['positive']+=int(proof)
            a['accurate']+=accurate
            a['false_positive']+=int(proof and not accurate)
            a['degree_'+str(r['degree'])+'_pass']+=int(proof)
            if proof and (label not in peak or hi>peak[label]['upper_ppq']):
                peak[label]=dict(key=k,upper_ppq=hi,lower_ppq=lo)
        stats[k]=[wire,proof,accurate,r['degree'],r['k'],room-charge]
        out.append(dict(key=k,source_line_sha256=h,word_sha256=c.sha(wire),accepted=proof,accurate=accurate,lower_ppq=lo,upper_ppq=hi,degree=r['degree']))
    pairs=[v==stats[('permuted',)+k[1:]] for k,v in stats.items() if k[0]=='original']
    need(len(pairs)==288,'permutation pairs')
    minimum_hot_margin=min(HOT_ERR-error(g,t,z,hot_q(g*z)) for g in cf.DIRS for t in range(-64,65) for z in range(-16,17))
    need(minimum_hot_margin>=0,'global hot error envelope')
    dest.mkdir(mode=0o700,parents=True)
    blob=''.join(code(r)+'\n' for r in out).encode()
    summary=dict(counts=counts,groups=groups,relative_error_units='1e-15',maximum_accepted=peak,checked_rows=len(out),
                 transfer_pairs=len(pairs),transfer_word_status_slack_degree_k_disagreements=pairs.count(False),
                 selected_polynomials=len(margins),cold_mesh_checks=len(margins)*129*33,minimum_cold_margin=min(a[-1] for a in margins.values()),
                 hot_error=HOT_ERR,minimum_hot_margin=minimum_hot_margin,hot_mesh_checks=6*129*33,answers_sha256=c.sha(path.read_bytes()),
                 coeff_sha256=c.sha(coeffpath.read_bytes()),verdicts_sha256=c.sha(blob))
    (dest/'cubic_verdicts.jsonl').write_bytes(blob)
    (dest/'cubic_summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps(summary))

if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('usage: python3 -IBS cubic_v24.py V22 CUBIC.jsonl COEFF.json NEW_FOLDER')
    audit(*map(Path,sys.argv[1:]))
