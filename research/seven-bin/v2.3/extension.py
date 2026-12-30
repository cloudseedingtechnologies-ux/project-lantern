"""Fresh synthetic sensitivity test. Four new paired streams each tried in two orders.
Protocol fixed before inspecting votes. Only proof search uses floating point.
"""
from pathlib import Path
import sys,random,io,json,collections,gzip,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s,certify as cf,verify_adaptive as va,contrast as ct
from sketch import need
ROOT=Path(__file__).parent
base=s.Bank
def streams():
    for j in range(4):
        s.fx.SEEDS=(0,0,23301+j)
        rows=s.fx.rows(2)
        q=list(s.fx.queries(230+j,512))
        for order in ('original','permuted'):
            r=list(rows)
            if order=='permuted':random.Random(23401+j).shuffle(r)
            yield 23301+j,order,r,q
def blocks():
    for seed,label,rows,qs in streams():
        st=s.Bank()
        for a,b,v in rows:st.append(a,b,v,1)
        block=[]
        for draw,T,g,u,d in qs:
            if not g:p=st.project(T,u,d)
            block.append(((label,seed,512,draw,T,g),st.ask(p,g,d)))
        yield st,block
def run(v22,dir,make):
    s.load(v22);s.blocks=blocks
    if make:
        import adaptive as ad
        ad.run(v22,dir/'extra_mixed.gz',['mixed'])
        ct.run(v22,dir/'extra_split.gz',None,make=True)
        return
    s.Bank=ct.bank_class()
    trials=[]
    with gzip.open(ROOT/'extra_mixed.gz','rt') as plain,gzip.open(ROOT/'extra_split.gz','rt') as pair:
        for st,qs in blocks():
            ctx,w,cases=cf.context(st,qs)
            cols=va.columns(st)
            spl=ct.split(st,ctx)
            use=0<spl[2] and 100*spl[3]<=spl[2]
            for k,Z,R,tar in cases:
                a,name,p1,b1=json.loads(next(plain))
                b,p2,b2=json.loads(next(pair))
                need(a==b==list(k) and name=='mixed','identity')
                piv,book=(p2,b2) if use else (p1,b1)
                need(len(piv)==len(set(piv)) and all(type(j)==int and 0<=j<len(cols) for j in piv),'bounds')
                first=None
                for ix,(lim,L,co) in enumerate(book):
                    if lim>512:break
                    need(lim==va.levels(512)[ix] and 0<=L<=lim and len(co)==L<=len(piv),'rung')
                    args=(ctx,w,st,cols,Z,R,tar,piv[:L],co)
                    ok=ct.eval_split(*args,spl)[0] if use else va.eval_one(*args)[0]
                    if ok:first=L;break
                trials.append([a,''.join(map(s.hexword,Z)),int(use),first])
        need(not pair.read(1) and not plain.read(1) and len(trials)==576,'coverage')
    dir.mkdir(exist_ok=False)
    (dir/'votes.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in trials))
    sys.path.insert(0,str(ROOT/'independent'))
    import check_frozen as ck
    powers=ck.exp_grid()
    dense={};summary=collections.defaultdict(collections.Counter)
    f=iter(trials)
    for seed,label,rows,qs in streams():
        for draw,T,g,u,d in qs:
            k,z,t,count=next(f)
            need(k==[label,seed,512,draw,T,g],'key')
            uid=tuple(k[1:])
            if label=='original':
                data=[(8*sum(i*j for i,j in zip(u,a))+g*sum(i*j for i,j in zip(d,b)),v,1) for a,b,v in rows]
                ok=ck.evaluate(data,ck.from_bf16(bytes.fromhex(z)),powers)[0]
                dense[uid]=(z,ok)
            word,acc=dense[uid];need(word==z and (count is None or acc),'accuracy')
            r=summary[label];r['calls']+=1;r['accurate']+=acc;r['wrong']+=1-acc;r['paired_route']+=t
            for cap in (0,64,128,192,256,320,384,448,480,512):r['pass_by_'+str(cap)]+=int(count is not None and count<=cap)
    (dir/'sensitivity.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),'--make' in sys.argv)
