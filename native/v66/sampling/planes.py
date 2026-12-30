"""Bit-sliced, shared-GQA fixed-cost residual sampler. FP64 reference."""
import itertools,csv,sys,struct,zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from pilot import samples,seal,key,decode,check,norm

def pack(pages):
    # Directory, 12 K blocks, four V index blocks, then 8 bit planes
    data=[b''.join(h+k[:64]+a[:64] for h,k,a,*_ in pages)]
    data.extend(k[i:i+4096] for h,k,*_ in pages for i in (64,4160,8256))
    data.extend(p[2][64:] for p in pages)
    data.extend(b''.join(p[i] for p in pages) for i in range(3,11))
    check(len(data)==25 and all(len(b)==4096 for b in data))
    return b''.join(data)
def read(buf,indices,q,hk,hv):
    # indices 0..7 high to low. 0 exposes exponent low bit.
    seen={}
    def get(i):
        if i not in seen:seen[i]=buf[4096*i:4096*(i+1)]
        return seen[i]
    check(0 in indices)
    keys=[];pages=[]
    for j in range(4):
        d=get(0)[1024*j:1024*j+1024];h=d[:896]
        check(zlib.crc32(h[:832])==struct.unpack_from('<I',h,832)[0])
        crc=struct.unpack_from('<10I',h,728)
        k=d[896:960]+b''.join(get(1+j*3+i) for i in range(3))
        check(zlib.crc32(k)==crc[0]);keys.append(key(k))
        idx=d[960:]+get(13+j)
        check(zlib.crc32(idx)==crc[1])
        p=[idx]
        for i in indices:
            part=get(17+i)[j*1024:j*1024+1024]
            check(zlib.crc32(part)==crc[2+i]);p.append(part)
        pages.append((np.frombuffer(h,'<f8',64),p))
    check(len(seen)==17+len(indices))
    x=np.vstack([hk,*keys]);W=q.astype(float)@x.T
    W=np.exp(W-W.max(1,keepdims=True));W/=W.sum(1)[:,None]
    return pages,W[:,len(hk):].reshape(len(q),4,128),W[:,:len(hk)]@hv

def predictor(buf,prefix,extra,q,hk,hv):
    indices=list(range(prefix))+([] if extra is None else [extra])
    pages,W,base=read(buf,indices,q,hk,hv)
    D=np.zeros_like(base);cap=np.zeros(len(q))
    for j,(m,b) in enumerate(pages):
        # Reconstruct each page's BF16 sign and exponent from the directory,
        # the four-bit palette indices and a single high bit plane.
        base+=W[:,j]@decode(b[:prefix+1],m)
        if extra is None:continue
        h=np.frombuffer(b[0],'u1')
        a=np.empty(8192,'u2')
        a[::2]=h[h[64:]>>4];a[1::2]=h[h[64:]&15]
        for i in range(h[16]):
            row,t=struct.unpack_from('<HB',b[0],17+i*3);a[row]=t
        sign=np.where(a>=128,-1.,1.)
        e=((a&127).astype(int)<<1)+np.unpackbits(np.frombuffer(b[1],'u1'))
        check(np.max(e)<255)
        slope=(sign*np.exp2(np.maximum(e,1)-134.)).reshape(128,64)
        bit=np.unpackbits(np.frombuffer(b[-1],'u1')).reshape(128,64)
        centered=W[:,j]-W[:,j].mean(1)[:,None]
        D+=centered@((bit-.5)*slope)
        cap+=norm(np.abs(centered)@np.abs(slope))*.5
    return base,D,cap

def run():
    rows=[]
    for label,k,v,q in samples():
        buf=pack([seal(k[i:i+128],v[i:i+128]) for i in range(4,516,128)])
        hk=np.vstack([k[:4],k[516:]]).astype(float)
        hv=np.vstack([v[:4],v[516:]]).astype(float)
        w=q.astype(float)@k.astype(float).T
        w=np.exp(w-w.max(1,keepdims=True));w/=w.sum(1)[:,None]
        y=w@v.astype(float)
        check(min(norm(y))>0)
        for blocks in range(19,25):
            prefix=blocks-18
            deterministic,_,_=predictor(buf,prefix+1,None,q,hk,hv)
            center,_,_=predictor(buf,prefix,None,q,hk,hv)
            tails=list(range(prefix,8))
            weights=np.array([2.**(7-i) for i in tails])
            # All possible extra bit-plane reads priced identically.
            diffs=[]
            for extra in tails:
                base,D,cap=predictor(buf,prefix,extra,q,hk,hv)
                check(np.array_equal(base,center) and (norm(D)<=cap+1e-13).all())
                diffs.append(D)
            diffs=np.array(diffs)
            delta=np.einsum('i,ihk->hk',weights,diffs)
            check(np.max(np.abs(center+delta-y))<1e-10)
            for mode in ('prefix','uniform','geometric','minimax_peak'):
                if mode=='prefix':
                    probs=np.array([1.]);est=deterministic[None]
                else:
                    probs=np.ones(len(weights)) if mode=='uniform' else weights
                    if mode=='minimax_peak':
                        lo,hi=0.,sum(weights)
                        for _ in range(55):
                            m=.5*(lo+hi)
                            if np.sum(weights/(m+2*weights))>1:lo=m
                            else:hi=m
                        probs=weights/(hi+2*weights)
                    probs=probs/probs.sum()
                    est=center+diffs*(weights/probs)[:,None,None]
                err=norm(est-y)
                bias=norm((np.einsum('i,ihk->hk',probs,est)-y).ravel())
                mse=probs@(err**2).sum(1)
                rel=probs@((err/norm(y))**2).mean(1)
                if mode!='prefix':
                    check(bias<1e-10)
                    peak=np.max(weights/probs-2*weights+sum(weights))
                    check(np.all(err<=peak*cap[None,:]+1e-10))
                    if mode=='minimax_peak':
                        check(peak<=2*(sum(weights)-1)+1e-10)
                    formula=np.sum((weights[:,None]**2/probs[:,None])*norm(diffs)**2)-np.sum(delta**2)
                    check(abs(formula-mse)<1e-10)
                if mode=='geometric':
                    lower=max(0,2*max(weights)-sum(weights))
                    risk=(sum(weights)**2-lower**2)*(cap@cap)
                    check(mse<=risk+1e-10)
                else:risk=None
                rows.append([label,blocks,mode,mse,rel,bias,float((err/norm(y)).max()),risk,len(probs)])
    with open('planes.csv','w',newline='') as f:
        wr=csv.writer(f);wr.writerow('label blocks mode stacked_mse mean_relative_mse norm_bias max_relative minimax_cap outcomes'.split())
        for row in rows:wr.writerow([format(x,'.9g') if isinstance(x,(float,np.floating)) else x for x in row])
    print('Blocks, mode, relative RMS percent, stacked MSE, worst observed relative percent, outcomes')
    for b in range(19,25):
        for m in ('prefix','uniform','geometric','minimax_peak'):
            x=np.array([[r[3],r[4],r[6],r[-1]] for r in rows if r[1:3]==[b,m]])
            print(b,m,'%.4f %.8g %.4f %d'%(100*np.sqrt(x[:,1].mean()),x[:,0].mean(),100*x[:,2].max(),x[:,3].sum()))

if __name__=='__main__':run()
