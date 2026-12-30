"""Physical tests for every newly covered tick, plus outside-list controls.
Use python3 -IBS rank/exercise.py BASE from a verified comparison supplement.
"""
from pathlib import Path
from collections import Counter
import hashlib,json,runpy,sys
BASE=Path(sys.argv[1]).resolve()
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(BASE/'post'),str(BASE/'scripts'),str(BASE/'example')]
def need(x):
    if not x:raise ValueError("control")
def js(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode('ascii')
def digest(x):return hashlib.sha256(x).hexdigest()
def read(file):return json.loads(file.read_bytes())
c=runpy.run_path(str(BASE/'post/all_ticks.py'))
import inspect_edges as edges
from inspect_edges import centered,im,directed,trial
ref=c['ref']
def tickset(p):
    t={a<<(149-k) for a,k,p,om in p['proofs']}
    need(len(t)==p['positive']==len(p['proofs']) and p['signed']==1+2*len(t))
    need(digest(b''.join(j.to_bytes(19,'big') for j in sorted(t)))==p['ticks_sha256'])
    return t
def main():
    new=read(HERE/'range.json')
    old=read(HERE/'swap.json')
    base=read(HERE.parent/'refined.json')['methods']['centered']
    prev={int(a)<<(149-k) for a,(k0,_) in base['table'].items() for k in range(k0,150)}
    first,final=tickset(old),tickset(new)
    need(prev<first<final and set(new['extra_positive'])==final-prev and set(old['extra_positive'])==first-prev)
    nom=next(j for j in range(1,1024) if j not in final)
    need(nom==new['first_missing'])
    for a,k,p,om in new['proofs']:
        need(centered.route(a<<(149-k))==(a,k))
        ell=(6*a).bit_length()
        need(centered.ORDERS[ell]==min(168,2*(820//ell)))
    result={}
    for name,selected in [('new',final-prev),('first_outside',{nom})]:
        ts=sorted(sign*t for t in selected for sign in (-1,1))
        hist=Counter()
        h=hashlib.sha256()
        for sign,rows,words in c['controls']():
            bank=ref.make_bank(rows)
            need(bank==trial.stream.build(rows))
            for t in ts:
                r=centered.decide(bank,t,im)
                g=ref.solve(bank,t)
                verdict='NO' if sign<0 else 'YES'
                need(r[3] and r[1]==verdict and g['words']==list(r[0])==words)
                need((verdict=='YES')==g['feasible'] and g['equality']==(not sign) and not g['zero'])
                checkties=len(g['proof']['ties'])
                need(checkties==(0 if sign else 64))
                hist[verdict]+=1;hist['ties']+=checkties;hist['nonzero_equality']+=not sign
                h.update(js([t,sign,r])+b'\n')
        result[name]=dict(signed_ticks=len(ts),physical=3*len(ts),summary=hist,computed=h.hexdigest())
    examples=[]
    for e in range(40,47):
        t,rows,poly=edges.edge(0,e,0)
        raw=trial.stream.build(rows)
        code,ties,status,data,_=directed.solve(t,rows)
        need(code=='0002'*10+'0000'*54 and ties==0 and status=='strict')
        methods={}
        for label,module in [('signed',edges.series),('expanded',edges.expanded),('centered',centered)]:
            r=module.decide(raw,t,im)
            need(trial.words(r[0])==code and r[1]=='YES')
            methods[label]=[r[1],r[8],bool(module.route(t))]
        examples.append(dict(ell_direct=e,tick=t,key=trial.key(t,rows),gap=directed.bracket(data),methods=methods))
    result['outside_route']=examples
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
