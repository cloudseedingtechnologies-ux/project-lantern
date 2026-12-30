"""Rebuild the two post hoc cases without importing the proposer or the primary receiver."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'capcheck'))
import verify as V
from verify import need
def read():
    poly={(r['radius'],r['degree']):r['coefficients_Q32'] for r in json.loads(
          V.a.pin(ROOT/'sources/v22/poly.json','poly.json'))['polynomials']}
    out=[]
    for label,head,rs,qs in V.sources('further'):
        if head[0]!='original' or head[1] not in (1988211,1988223):continue
        first=head[1]==1988211
        target=(0,2,16) if first else (5,1,16)
        (k,u,d),=[q for q in qs if tuple(q[0][3:])==target]
        doc=dict(rows=[dict(a=a,b=b,v=v,mass=m) for a,b,v,m in rs],queries=[dict(u=u,d=d,T=k[4],gain=k[5])])
        if not first:V.same(doc,json.loads((ROOT/'live/input.json').read_bytes()))
        packet=json.loads((ROOT/'live'/('first.json' if first else 'proof.json')).read_bytes())
        need(packet['input_sha256']==V.seal(doc) and packet['limit']==128 and packet['contract']==[10,200],'source identity')
        private=('private','synthetic',512,0,k[4],k[5])
        s,g,m=V.prepare(private[:3],rs,poly);x=s.query(private,u,d)
        V.same(m,packet['state'])
        proof,extras=packet['proofs']
        pk,=proof
        r,z,route=V.verify_one(x,u,d,g,m,pk)
        need(z is None,'first fit was not withheld')
        extra,=extras
        need(pk[0]==extra[0] and 0<len(extra[1])<=24,'retry')
        seen=set(pk[1]);work=r['attempted'];trials=r['rungs']
        for ids,w in extra[1]:
            need(z is None,'extraneous fit');seen.update(ids)
            r,z,route=V.verify_one(x,u,d,g,m,[extra[0],ids,[[len(ids),w]]])
            work+=r['attempted'];trials+=1
        V.same(packet['answers'],[r])
        need(z and z!=x.Z and r['original']=='MISS' and r['terms']<=128 and
            work==packet['costs'][0]['attempted'] and trials==packet['costs'][0]['proof_count'],'accounting')
        box=V.a.DenseBox(x)
        orig=box.check(x.Z,10);new=box.check(z,200)
        need(orig[0]=='MISS' and new[0]=='PASS','unproved')
        out.append(dict(key=k,proven_prior=orig,proven_replacement=new,terms=r['terms'],
            attempted=work,n_fits=trials,distinct=len(seen),words=r['hex']))
    need(len(out)==2,'missing proof')
    return out
if __name__=='__main__':print(json.dumps(read(),sort_keys=True,indent=2))
