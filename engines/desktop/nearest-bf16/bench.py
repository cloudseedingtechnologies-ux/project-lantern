"""Three rotated CPU comparisons, one presentation per unique input.
Optional. Requires existing NumPy and SciPy. Use a new path for the measurements."""
import os,sys,json,gzip,time,platform,statistics,hashlib
from pathlib import Path
from time import process_time_ns as tick
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import panel,nearest,numpy,scipy
from run import readbase,put,need,sha
METHODS=['wide','pair','raw']
def essentials(rows):
    return [[r['key'],r['old_hex'],r['original'],r['hex']] for r in rows]
def one(method,L,raw,rs,qs,poly):
    t=tick()
    if method=='raw':st=raw.Raw(rs,poly)
    else:st,m=L.seal(rs,poly)
    s=tick()
    if method=='pair':
        p=nearest.plan(L,st);u=tick()
        packet=nearest.invent(L,st,m,qs,p)
        data=nearest.check(L,st,m,qs,packet)
    elif method=='wide':
        u=s
        data,proof=L.ask(st,m,qs)
    else:
        u=s;data=list(st.run(qs,True))
    brief=essentials(data)
    digest=sha(L.canonical(brief))
    q=tick()
    return dict(method=method,preparation=s-t,qr=u-s,answers=q-u,total=q-t,digest=digest)
def summarize(records):
    values={}
    for n in (128,256,512,0):
        group=values[str(n)]={}
        for m in METHODS:
            runs=[{k:sum(item[k] for item in records if item['method']==m and item['rotation']==j and
                (n==0 or item['size']==n)) for k in ['preparation','qr','answers','total']} for j in range(3)]
            group[m]=dict(runs=runs,median_ns=statistics.median(x['total'] for x in runs))
    return values
def run(base,dest):
    L=readbase(base)
    sys.path.insert(0,str(base/'study'))
    import direct
    now=tick()
    poly=L.coeffs(base/'sources')
    inputs=list(panel.inputs(L))[::2]
    raw=gzip.decompress((panel.HERE/'fresh/calls.jsonl.gz').read_bytes())
    need(sha(raw)=='9ff2b0f9b4750caee825571cf13f5089da92dc8952ef657d0eba18f6a7c84745','source traces')
    expected=list(map(json.loads,raw.splitlines()))[::2]
    prep=tick()-now
    # Charge imports by identifying them as outside the timed window. Warm
    # caches once per method on the same one of the 24 streams.
    warm=[]
    for name in METHODS:warm.append(one(name,L,direct,*inputs[0][1:],poly))
    logs=[]
    for turn in range(3):
        for index,((key,rs,qs),doc) in enumerate(zip(inputs,expected,strict=True)):
            need(list(key)==doc['stream'],'wrong input')
            roll=(turn+index)%3
            for stage,m in enumerate(METHODS[roll:]+METHODS[:roll]):
                row=one(m,L,direct,rs,qs,poly)
                prior=doc['baseline' if m=='wide' else 'outputs']
                need(row['digest']==sha(L.canonical(essentials(prior))),'comparative output mismatch')
                logs.append(dict(head=key,size=len(rs),stage=stage,rotation=turn,**row))
            if (index+1)%8==0:print('rotation',turn+1,'stream',index+1,flush=True)
    result=dict(seconds_per_unit=1e-9,clock='process_time_ns',threads_per_library=1,
         python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,
         prepare_inputs=prep,warmup=warm,records=logs,summary=summarize(logs))
    print(put(dest,result))
if __name__=='__main__':
    os.umask(0o077);run(*map(Path,sys.argv[1:]))
