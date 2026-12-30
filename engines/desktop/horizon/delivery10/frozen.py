"""Call the unmodified, sealed 1.0 reader on every eligible stream from corrected evidence.
A caught reserve assertion is a failed request. Its would-be result is never counted.
"""
import sys,json,lzma,hashlib
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'horizon10'))
import compact as ck,repair,tensor,grade,pin
from spectrum import sha,need
from assay import dumps,fmt,numeric
def read(p):return json.loads(p.read_bytes())
def pack(r):
    return [r['y'],r['w'],r['v'],r['b'],r['risk']]
def scan(src,out):
    pin.check()
    out.mkdir(mode=0o700)
    fields=read(src/'receipt.json')['files']
    for k,v in fields.items():need(sha((src/k).read_bytes())==v,'original data')
    stats=Counter();plans=Counter()
    with lzma.open(src/'wires.xz','rb')as buf,lzma.open(src/'ledger.jsonl.xz','rt')as idx,lzma.open(out/'compare.jsonl.xz','xt',preset=2)as stream:
        for z in map(json.loads,(src/'streams.jsonl').read_text().splitlines()):
            a=buf.read(20480);need(z['raw']==sha(a),'raw')
            s=ck.make(a)
            if s:
                q=tensor.add(s).seal
                need(q.digest==z['setup']['Ray']['packet'],'input')
            for j in range(1,z['planner']['horizon']+1):
                e=json.loads(next(idx))
                need((z['id'],j)==(e['id'],e['index']),'id')
                stats['total']+=1
                if not s:
                    stats['capacity']+=1
                    continue
                stats['eligible']+=1
                route=z['planner']['route']
                x,y=e['q']
                original=e['results']['Ray']
                v=dict(id=z['id'],i=j,q=[x,y],route=route,corrected=pack(original))
                try:r=repair.ask(q,x,y)
                except ValueError as exc:
                    t,=exc.args
                    need(type(t)is tuple and t[0]=='reserve' and t[1]==s.n and t[2]==e['stage']['groups'] and t[-1]<t[-2],'exception')
                    v.update(frozen=['ERROR','',None,None,None],exception=t)
                else:
                    w=fmt(r['words']);d=r['decision']
                    v.update(frozen=[d,w,r['credits'],r['visits']*512+r['public_reads'],r['uncertain']],plan=r['plan'],bound=r['reserve'],denied=r['denied'])
                    if r['denied']:need(d=='HOLD' and not w and not r['stages'],'partial')
                    if d!='HOLD':
                        need((d=='YES')==(e['truth']=='POSSIBLE'),'truth')
                        if d=='YES':
                            target=tuple(int(h,16) for h in e['nearest'].split())
                            need(not any(a!=b and not (r['uncertain']&(1<<i))for i,(a,b)in enumerate(zip(target,r['words'],strict=True))),'proof')
                            if w!=e['nearest']:
                                ref,*_=grade.truth(grade.sp.unpack(a),(x,y))
                                need(ref.check(r['words'])[0]=='PASS','outcome')
                    key=tuple(r['plan']),tuple(e['stage']['plan'])
                    plans[str(key)]+=1
                left=v['frozen'];right=v['corrected']
                for pref in (('all_','selected_') if route=='Ray'else ('all_',)):
                    stats[pref+left[0]]+=1
                    if left[0]=='YES'and right[0]!='YES':stats[pref+'lost']+=1
                    if left[0]!='YES'and right[0]=='YES':stats[pref+'gained']+=1
                    if left[0]=='YES'and right[0]=='YES'and left[1]!=right[1]:stats[pref+'altered_words']+=1
                    if left[0]!='ERROR':
                        for i,name in [(2,'price'),(3,'bytes')]:
                            stats[pref+name+'_frozen']+=left[i]
                            stats[pref+name+'_new']+=right[i]
                        if left[2]>right[2]:stats[pref+'cheaper']+=1
                        if left[2]<right[2]:stats[pref+'costlier']+=1
                        if left[4]!=right[4]:stats[pref+'changed_risk']+=1
                stream.write(dumps(v)+'\n')
        need(not buf.read() and not idx.read(),'past end')
    result=dict(stats=stats,plans=plans,bindings=fields,sha=sha((out/'compare.jsonl.xz').read_bytes()))
    with (out/'receipt.json').open('x')as f:f.write(dumps(result)+'\n')
    print(dumps(stats))
if __name__=='__main__':scan(*map(Path,sys.argv[1:]))
