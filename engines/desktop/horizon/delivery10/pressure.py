"""Execute the separately published correction on physical inputs from the independent audit."""
import sys,ast,runpy,json,hashlib
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
R=Path(__file__).resolve().parents[1]
D=R/'horizon_audit/deliver'
sys.path.insert(0,str(R/'meridian11'))
import reader11 as x,grade,repair,tensor,reach
from spectrum import need,sha,old
from assay import fmt
def key(s):
    x=max(-128,min(128,s//15))
    return x,s-15*x
def sources():
    m=(D/'SHA256SUMS').read_bytes()
    need(sha(m)=='d204781599f309cb7ceaa55642dc31f8010313e3e6684775a0a15000766a3633','pin')
    for r in m.decode().splitlines():need(sha((D/r[66:]).read_bytes())==r[:64],'case pin')
    name=runpy.run_path(str(R/'budget480/deliver/contact.py'))
    env=dict(a=SimpleNamespace(key=key,check=need,CONTROL=name))
    for f,defs in [('reserve',['tied','contact']),('dual',['forced']),('tensor_audit',['orientation'])]:
        p=D/(f+'.py')
        root=ast.parse(p.read_text())
        use=[n for n in root.body if isinstance(n,ast.FunctionDef)and n.name in defs]
        need(len(use)==len(defs),'fixture import')
        exec(compile(ast.Module(body=use,type_ignores=[]),str(p),'exec'),env)
    return env
def cases():
    env=sources()
    old=json.loads((D/'reserve.json').read_bytes())['rows']
    for v in old:
        n=v['scores']
        rows=env['contact'](n) if v['id'].startswith('residual')else env['tied'](n,v['mode']=='Lift')
        yield 'reserve',v['id'],(15,1),rows,v
    for n in (239,290,470,511):yield 'dual',str(n),(15,1),env['forced'](n),None
    for b in (True,False):
        for s in (1,-1):
            yield 'transpose',str(b),(3*s,s) if b else (s,3*s),env['orientation'](b),None
def main():
    result=[];c=Counter()
    for group,name,q,rows,rec in cases():
        raw=old.pack(rows)
        s=x.ck.make(raw)
        ev=x.witness.prepare(s)[0]
        ray=tensor.add(s)
        b=lambda t:repair.ask(ray.seal,*q,t)
        d=lambda t:x.compact_call(ev.seal,*q,t)
        ref,k,possible,zeros,ties=grade.truth(rows,q)
        need(possible=='POSSIBLE','feasibility')
        ret=dict(id=name,group=group,q=q,raw=sha(raw),sites=s.n,nearest=fmt(k),ties=ties,zeros=zeros)
        for tag,fn,o in [('Ray',b,ray),('Arc',d,ev)]:
            z=fn(24576)
            v=grade.assess(z,ref,k,possible,True)
            v.update(cuts=grade.captest(z,fn),direct=z.get('direct',False),fee=o.fee,packet=o.seal.digest,proofs=o.proofs,state=o.status)
            ret[tag]=v
            c[tag+'_wrong']+=bool(v['mismatch'])
            c[tag+'_signed']+=v['cert']
            c[tag+'_query']+=v['v']
            c[tag+'_witness']+=v['fee']
            c[tag+'_direct']+=v['direct']
        if rec:
            mode=rec['mode']
            call=lambda t:reach.ask(s,*q,mode,t)
            r=call(24576)
            v=grade.assess(r,ref,k,possible,True)
            dy=rec['diagnostic']
            need((s.raw,fmt(k),v['v'],r['reserve'],v['w'],list(r['plan']))==
              (rec['raw'],rec['nearest'],dy['actual'],dy['bound'],dy['words'],dy['plan']),'alternate dispatch')
            ret.update(old=rec['original'],fixed=v,mode=mode,cuts=grade.captest(r,call))
            c['original_'+rec['original']['status']]+=1
            c['same_mode_recovered']+=int(v['y']=='YES' and rec['original']['status']!='YES')
        c[group]+=1
        result.append(ret)
    print(json.dumps(dict(counts=c,rows=result),indent=2,sort_keys=True))
if __name__=='__main__':main()
