"""Explicit information-loss controls for the synthetic attention receiver."""
from pathlib import Path
import sys,json,os,math,gzip
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import endpoints as E
from endpoints import R,need,ROOT
sys.path.insert(0,str(ROOT/'independent'))
import oracle as O

def aliases(a,k,sentinel):
    rows=[]
    for j in range(k+1):
        m=math.comb(k,j)
        for sign in (-16,16):
            for mass in ([1,m-1] if sign<0 and j==1 else [m]):
                rows.append(((j-k//2,0,0),(0,)*61,(sign,sign,0,a*(-1)**(k-j))+(0,)*60,mass))
    if sentinel:
        for s in (-16,16):
            for t in (-14,14):
                rows.append(((0,)*3,(0,)*61,(s,s,s//16,t)+(0,)*60,1))
    return rows
def finite(k):
    return [((j-k//2,0,0),(0,)*61,(16*(-1)**(k-j),)+(0,)*63,math.comb(k,j))
            for j in range(k+1)]
def data():
    for sentinel,kk in ((False,(7,8,9)),(True,(7,8))):
        for k in kk:
            name=('padded' if sentinel else 'twins')+str(k)
            for a in (13,16):
                yield name,a,aliases(a,k,sentinel)
    for k in range(1,11):
        yield 'degree'+str(k),16,finite(k)
def snapshot(st):
    # Compare actual components by equality, independently of any fingerprint.
    h=st.side
    return (st.n,st.m,st.pairs,st.keys,st.ax,st.U,st.blobs,st.slots,st.sw,st.geo,
        h.paired,h.bits,h.units,h.codes,h.deltas,h.groups,h.cov,h.L,h.cross,st.arm,st.target)

def run(path,replay=False):
    basis=R.coeffs(ROOT/'sources')
    pg=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    tests=[];evidence=[];inputs=[];pairs=[];buffers={}
    ref=iter(json.loads((path/'proofs.json').read_bytes())) if replay else None
    for name,a,rows in data():
        st,meta=R.seal(rows,basis)
        question=(('fixture',name,len(rows),0,1,0),(1,0,0),(0,)*61)
        prior=snapshot(st)
        packet=E.seal(rows,st)
        ans,trace=R.ask(st,meta,[question],next(ref) if replay else None)
        evidence.append(trace)
        r=ans[0]
        route,z=E.fallback(st,question,r,packet)
        numbers=O.densify([row[:3] for row in rows],'initial')
        block=[(*v[:-1],row[3]) for v,row in zip(numbers,rows,strict=True)]
        true,prior_words=O.problem(block,(0,1,0,question[1],question[2]),pg)
        box=O.summed(true)
        need(r['old_hex']==prior_words,'old mismatch')
        raw=O.judge(box,prior_words)
        after=O.judge(box,z) if z else None
        if z:need(after['status']=='PASS' and ((z==prior_words)==(raw['status']=='PASS')),'wrong original')
        if route=='replaced':need(after['upper_ppq']*200<=10**15,'replacement quality')
        if name.startswith(('twins','padded')):
            need(r['hex'] is None and raw['status']=='FAIL' and not any(O.decode(prior_words)),'wrong twin status')
            if name.startswith('padded'):need(packet==b'\x00' and z is None,'unavailable must refuse')
            else:need(route=='replaced','missing simple recovery')
            if a==13:buffers[name]=prior,meta,r,trace,packet,box
            else:
                snap,state,first,w,flags,b= buffers.pop(name)
                need(prior==snap and meta==state and first==r and trace==w,'differing summary')
                need((packet==flags)==name.startswith('padded'),'incorrect distinction')
                need(9*16>11*13,'disjoint ranges')
                if packet!=flags:
                    try:E.verify_tag(rows,st,flags)
                    except ValueError:pass
                    else:raise ValueError('wrong declaration accepted')
                    # If the preparation were not bound, the other proposal would be unsafe.
                    wrong=tests[-1]['delivered']
                    need(O.judge(box,wrong)['status']=='FAIL','wrong flags insufficiently tested')
                pairs.append(dict(family=name,identical_original_components=True,same_trials=True,same_packet=packet==flags,
                    original_state=meta['seal'],incompatible_numerators=[143,144]))
        tests.append(dict(name=name,amplitude=a,rows=len(rows),total_mass=st.n,arm=meta['arm'],
            original=r['old_hex'],classification=r['original'],prior=r['method'],old_error=raw,
            delivered=z,delivery=route,result=after,packet=packet.hex(),terms=r['terms'],
            extended_state=R.phash(['endpoint-v1',meta['seal'],packet.hex()])))
        inputs.append(dict(name=name,amplitude=a,records=rows,question=question))
    if ref is not None:need(next(ref,None) is None,'extra records')
    need(not buffers,'broken twin')
    check=Counter((t['prior'],t['delivery']) for t in tests)
    report=dict(experiment='20 severe and positive controls outside the portfolio',
                before=dict(Counter(t['prior'] for t in tests)),after=dict(Counter(t['delivery'] for t in tests)),
                transitions=[dict(before=k[0],after=k[1],n=v) for k,v in sorted(check.items())],
                tests=tests,pairs=pairs,proven_gap='9*16 - 11*13 = 1',
                worst_changed_upper_ppq=max(t['result']['upper_ppq'] for t in tests if t['delivery']=='replaced'))
    files={'report.json':report,'proofs.json':evidence,'inputs.json':inputs}
    if not replay:
        path.mkdir(mode=0o700)
        for k,t in files.items():R.dump(path/k,t)
    else:
        for k,t in files.items():need(R.canonical(json.loads((path/k).read_bytes()))==R.canonical(t),'drift '+k)
    print(json.dumps({k:v for k,v in report.items() if k not in ('pairs','tests')},sort_keys=True))

if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:run(ROOT/'limits/evidence',True)
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':run(Path(sys.argv[2]))
    else:raise SystemExit('trial.py [--propose FRESH_DIRECTORY]')
