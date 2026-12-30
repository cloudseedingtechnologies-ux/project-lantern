from v67 import *
from inputs import samples
import io67
from exercise import exact_err
from reference import ref
from wire import check
from collections import defaultdict
import csv, time, json, hashlib, platform, sys
from pathlib import Path
from collections import Counter

def save_csv(path,entries):
    with open(path,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(entries[0]))
        writer.writeheader();writer.writerows(entries)
def pread(blob):
    touched=set();calls=[]
    def reader(i,n):
        check(0<=i<i+n<=23)
        for j in range(i,i+n):
            check(j not in touched);touched.add(j)
        calls.append((int(i),int(n)))
        return blob[i*PAGE:(i+n)*PAGE]
    return reader,touched,calls

def scalar(blob):
    if blob[3]==1:return blob
    check(blob[3]==4)
    d=bytearray(blob)
    off=1752+struct.unpack_from('<I',d,4)[0]
    x=np.frombuffer(blob,'u1',216,off).reshape(-1,4).max(1)
    d[3]=1; d[off:off+216]=x.tobytes()+bytes(162)
    off=11*PAGE-4
    d[off:off+4]=struct.pack('<I',zlib.crc32(d[:off]))
    return bytes(d)

def ground(k,v,q):return [ref(k.astype(float),v.astype(float),a.astype(float)) for a in q]
def fail(f):
    try:f()
    except ValueError:return
    raise AssertionError('unexpected acceptance')
def inspect_encoding(blob,src,weights0,hot_rows,mode,T):
    # Audit each candidate bound directly in integer arithmetic. Offline truth
    # only, independent of the scheduler and charged reads.
    P=CrossStore(pread(blob)[0]) if mode in ('multi','one','spectral') else Store(pread(blob)[0])
    truth=scaled(src)<<15
    x=np.array([w[hot_rows:] for w,_,_ in weights0],object).reshape(len(weights0),4,128)
    err=np.zeros((4,4,len(weights0),64),object)
    for j in range(4):
        for l in range(4):
            est=P.get(j,l)
            if l==3:
                est=scaled(val(est))<<15
                check(np.array_equal(est,truth[128*j:128*(j+1)]))
            err[j,l]=dot(x[:,j],truth[128*j:128*(j+1)]-est)
    residual=err[np.arange(4),states].sum(1)
    gap=np.array([(u-l)*256*S for _,l,u in weights0],object)
    check(np.all((residual**2).sum(-1)<=(T-gap)**2))
    return int(T.size)

def run():
    start=time.time()
    digest=hashlib.sha256(Path('inputs.npz').read_bytes()).hexdigest()
    check(digest=='d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647')
    frozen={(z['label'],int(z['t'])):z for z in csv.DictReader(open('native.csv')) if z['mode']=='1'}
    ios=[];hist=[];stamps=[];cases=[];radii=[];audit=Counter();shifts=[]
    rng=np.random.default_rng(666670)
    for label,k,v,q in samples():
        hk,hv=[np.vstack((data[:4],data[516:])) for data in (k,v)]
        cold=k[4:516];V=v[4:516]
        st0=time.perf_counter()
        b0=seal(cold,V);st1=time.perf_counter()
        bb=build(cold,V,3);st2=time.perf_counter()
        check(len(bb)==len(b0)==23*PAGE and b0[11*PAGE:]==bb[11*PAGE:])
        free=11*PAGE-1756-struct.unpack_from('<I',b0,4)[0]
        narrow=scalar(bb)
        hist.append(dict(label=label,free=free,width=bb[3],added_bytes=54*bb[3],remainder=free-54*bb[3]))
        stamps.append(dict(label=label,v66_seal_ms=round(1000*(st1-st0),2),v67_seal_ms=round(1000*(st2-st1),2)))
        x=np.array(q,float);rd=rng.normal(size=q.shape)
        rd*=np.linalg.norm(q,axis=1,keepdims=True)/np.linalg.norm(rd,axis=1,keepdims=True)
        for kind,qq in [('archive',x),('zero',x*0),('cool',x*.25),('sharp',x*2),('extreme',x*8),('other',rd)]:
            qq=np.rint(qq*(1<<40))/(1<<40)
            refs=ground(k,v,qq)
            for mode,blob in [('v66',b0),('clip',b0),('spectral',bb),('one',narrow),('multi',bb)]:
                if kind!='archive' and mode not in ('v66','multi','one'):continue
                loader=Store if mode in ('v66','clip') else CrossStore
                source=loader(pread(blob)[0]);check(np.array_equal(source.k,cold))
                wt=list(weights(np.vstack([hk,source.k]),qq))
                T=bounds(source,wt,len(hk),mode)
                if kind=='archive':
                    audit[mode]+=inspect_encoding(blob,V,wt,len(hk),mode,T)
                    if mode=='v66':
                        for i,(_,lo,hi) in enumerate(wt):
                            radii.append(dict(label=label,head=i,relative_mass_width=(hi-lo)/lo,
                                               mass_norm_penalty_per_unit=(hi-lo)*256/lo))
                for percent in ([5,10,15] if kind=='archive' else [10]):
                    t=Fraction(percent,100);read,touched,calls=pread(blob)
                    path=[];st=loader(read);ans,s,stage,adj=route67(st,hv,wt,T,t,history=path)
                    if kind=='archive' and mode in ('v66','multi','one'):
                        ios.extend(io67.replay(blob,label,mode,percent,path))
                    check(len(touched)==int(11+s.sum()))
                    worst=exact_err(ans,refs,t)
                    if kind=='archive' and mode=='v66':
                        z=frozen[label,percent]
                        check(len(touched)==int(z['blocks']) and list(s)==[int(z[i]) for i in 'abcd'])
                    dest=cases if kind=='archive' else shifts
                    dest.append(dict(label=label,kind=kind,heads=len(q),pct=percent,mode=mode,
                             blocks=len(touched),requests=len(calls),extra_stages=stage,adjusted=adj,
                             levels='-'.join(map(str,s)),max_relative=round(worst,11)))
        # Fail closed on a mutated pair summary or consumed payload.
        off=11*PAGE-4-free
        bad=bytearray(bb);bad[off]^=1
        fail(lambda:CrossStore(pread(bad)[0]))
        bad=bytearray(bb);bad[11*PAGE]^=1
        fail(lambda:CrossStore(pread(bad)[0]).get(0,1))
        fail(lambda:CrossStore(pread(bb[:11*PAGE-1])[0]))
        print(label,round(time.time()-start,1),flush=True)
    check(q45([0]*64,0,1,1,Fraction(1,10)) is None)
    for file,rows in [('panel',cases),('stress',shifts),('seal',hist),('masses',radii),('timing',stamps),('io',ios)]:save_csv(file+'.csv',rows)
    def summary(rows):
        return {mode:{'blocks':sum(z['blocks'] for z in grp),'requests':sum(z['requests'] for z in grp),
          'extra_stages':sum(z['extra_stages'] for z in grp),'max_rel':max(z['max_relative'] for z in grp),
          'head_checks':sum(z['heads'] for z in grp),'cases':len(grp),'adjusted':sum(z['adjusted'] for z in grp)}
          for mode in sorted(set(z['mode'] for z in rows)) for grp in [[e for e in rows if e['mode']==mode]]}
    receipt=dict(archive=summary(cases),perturbations=summary(shifts),enclosures_tested=dict(audit),
                 max_mass_width=max(r['relative_mass_width'] for r in radii),input_sha256=digest)
    print(json.dumps(receipt,indent=2))
    Path('receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    print(platform.platform(),sys.version,np.__version__,'elapsed',round(time.time()-start,2))
if __name__=='__main__':run()
