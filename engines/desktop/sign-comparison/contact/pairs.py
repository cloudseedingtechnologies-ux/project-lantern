"""Post-F exact proof by paired midpoint slacks.
Reads physical rows and supplied words before comparing any recorded grades.
This is an offline audit, with no claim about a fixed operation schedule.
"""
from pathlib import Path
from collections import Counter
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import need,digest,js,unpack,units,margin,certify
from f_check import lines
def witness(d,n,z):
    # Candidate V_i = D - 2 sign N_i for zero-unit lanes partnered with
    # either sign of a one-unit word. Final polynomial test is authoritative.
    partners={}
    for j,(col,w) in enumerate(zip(n,z,strict=True)):
        if abs(w)==1:
            partners[tuple(99*w*b-di for b,di in zip(col,d,strict=True))]=j
    pairs=[]
    for i,(col,w) in enumerate(zip(n,z,strict=True)):
        if w:continue
        for sign in (-1,1):
            j=partners.get(tuple(99*sign*b for b in col))
            if j is not None:
                pairs.append([i,j,sign])
    return pairs

def check(d,n,z,t,pairs,guard,poly):
    if not guard or not pairs:return None,None
    q=[0]*13;strict=False;proof=[]
    for i,j,sign in pairs:
        if not (0<=i<64 and 0<=j<64 and z[i]==0 and abs(z[j])==1 and sign in (-1,1)):
            return None,None
        if any(99*(z[j]*b-sign*a)!=m for a,b,m in zip(n[i],n[j],d,strict=True)):
            return None,None
        v=[m-2*sign*a for a,m in zip(n[i],d,strict=True)]
        for r,b in enumerate(v):
            for s,c in enumerate(v):
                q[r+s]+=b*c
        vote,rule,_=certify(v,abs(t))
        if vote not in (0,1):return None,None
        strict|=vote==1
        proof.append([vote,rule])
    if len(poly)!=13 or any(2*x!=-99*y for x,y in zip(poly,q)):return None,None
    # With a nonzero slack, the nearest answer fails. A sum of zeros
    # certifies equality for these words. No use of transcendence is required.
    return ('NO' if strict else 'YES'),proof

def main():
    inputs=lines('inputs','2c825f35d65dbb18dc06f3361d5a20042be573ee65939a57a2aa770c6dc3a871')
    words=lines('raw','1bb7f3a3e20015c1eddc6327098a55b34b09640c141c348d3f6aeadb225e05d7')
    cases=[];counts=Counter();recover=[];reject=Counter();routes=Counter()
    for (k,_,i,t,rows,_),(m,h,raw,_) in zip(inputs,words,strict=True):
        need(i==h==len(cases) and k==m==digest(js([t,sorted(rows)])),'request')
        code=raw['centered'][0]
        d,n,z=unpack(t,rows,code)
        # Establish both neighboring comparisons for each actual word.
        guard=True;ties=0
        for col,w in zip(n,z,strict=True):
            for side in (-1,1):
                midpoint=units(w)+units(w+side)
                v=[side*(m*midpoint-2*b) for b,m in zip(col,d)]
                vote=certify(v,abs(t))[0]
                guard &= vote==1 or (vote==0 and w%2==0)
                ties+=vote==0
        need(guard,'nearestness')
        poly=margin(d,n,z)
        first,how,_=certify(poly,abs(t))
        direct=None if first is None else ('YES' if first>=0 else 'NO')
        pairs=witness(d,n,z)
        answer,proof=check(d,n,z,t,pairs,guard,poly)
        if answer is not None:
            need(answer==direct or direct is None,'direct conflict')
            routes.update(v[1] for v in proof)
            for label,edits in (
                ('missing_guard',(pairs,False,poly)),
                ('changed_leading_coefficient',(pairs,True,poly[:-1]+[poly[-1]+1])),
                ('changed_orientation',([[pairs[0][0],pairs[0][1],-pairs[0][2]]]+pairs[1:],True,poly)),
                ('missing_pairs',([],True,poly))):
                if label=='changed_orientation' and not any(n[pairs[0][0]]):continue
                need(check(d,n,z,t,*edits)==(None,None),'negative control')
                reject[label]+=1
        counts[(direct or 'OPEN')+'_'+(answer or 'skip')]+=1
        if direct is None:recover.append(i)
        cases.append([k,digest(code.encode()),ties,direct,how,answer,pairs,proof])
    pin=digest(js(cases))
    ref=json.loads((HERE/'f_check.json').read_bytes())
    need(len(cases)==256 and digest(js(ref['records']))==ref['pre_grading_digest'],'pre-grade')
    truthpin=json.loads((HERE.parent/'panel/draw.json').read_bytes())['truth']['stored']
    truth=lines('truth',truthpin)
    final=Counter()
    for r,prev,(k,i,grade,_) in zip(cases,ref['records'],truth,strict=True):
        need(r[0]==prev[0]==k and r[1]==prev[1] and r[2]==prev[5]==len(grade['proof']['ties']),'pairing')
        need((r[3] or 'OPEN')==prev[3] and prev[4] and r[4]==prev[6],'original attempt')
        out=r[3] or r[5] or 'OPEN'
        need(out in ('OPEN','YES' if grade['feasible'] else 'NO'),'wrong sign')
        final[out]+=1
    print(json.dumps(dict(attempt_to_pair=counts,final=final,indices_rechecked=recover,slack_proofs=routes,
                          altered_controls_rejected=reject,pre_grading_digest=pin,cases=cases),
                     sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
