"""Offline deterministic audit. No Carbon code is executed. CPython 3.12 or later."""
import pathlib,sys,hashlib,collections,json,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from support import vote,terms,round_mode
from reconstruct import model
def sha(s):return hashlib.sha256(s).hexdigest()
def verify_source(src):
    m=(src/'SHA256SUMS').read_bytes()
    require(sha(m)=='bd37fd549cc285a74dd3ad60fb7ca5255853df8c1dec96753477a39a689f6158','manifest')
    for t in m.decode().splitlines():require(sha((src/t[66:]).read_bytes())==t[:64],t)
def encode(v):
    h=''.join(struct.pack('>d',float(x)).hex() for x in v)
    require(vec(h)==v,'binary64')
    return h
def format_ok(v,mode):
    require(all(round_mode(float(x),mode)==x for x in v),'target lattice')
    if mode:
        for x in v:
            y=struct.pack('>f',float(x))
            require(F(struct.unpack('>f',y)[0])==x and (mode==1 or y[2:]==b'\0\0'),'mode')
def intersections(results):
    a={}
    for k,q in itertools.combinations(results,2):
        x=results[k];y=results[q]
        a[k+' to '+q]=dict(kept=len(x&y),added=len(y-x),lost=len(x-y),lost_ids=sorted(x-y))
    return a
def ablation(src,out):
    keys=['m0','m1','m2','m3','m3b','m4','m5']
    sets={k:set() for k in keys};z0_count=zstar_count=extra_count=0
    counts=collections.Counter();recovered=[];model_hashes={}
    with (out/'ablation.csv').open('x') as a:
        wr=csv.writer(a,lineterminator='\n')
        wr.writerow(['trial','row_sha256']+keys+['new_z0_test','scaled_upper','triangles_charged','M5_to_new'])
        for i,row in enumerate((src/'logs/trials_o0.ndjson').read_bytes().splitlines(keepends=True)):
            r=json.loads(row)
            require(r['trial']==i and all(type(r[k])==bool for k in keys),'key')
            for k in keys:
                if r[k]:sets[k].add(i)
            inputs=case(r);z0=vec(r['z0_hex'])
            require(z0==centroid(inputs),'z0 reference')
            data=prepare(inputs,z0)
            name,bound,cnt=cert2(data)
            require(bound is not None and bound<=0,'uncertified z0 '+str(i))
            counts[name]+=1
            ok,n=exact(data)
            require(ok,'exhaustive z0 '+str(i));z0_count+=n
            if not r['m5']:recovered.append(i)
            require(r['used_apollonius_zstar']==(r['m5'] and not r['m4']),'flag')
            if r['m4']:require(r['z_best_hex']==r['z0_hex'],'M4 output')
            hidden=r['m3b'] and not r['m3'] and r['m4']
            if not r['m4'] or hidden:
                h=model(inputs)
                if hidden:
                    model_hashes[i]=h
                    ok,n=exact(prepare(inputs,vec(h)))
                    require(ok,'modeled M3b rescue');extra_count+=n
                else:
                    require(h==r['z_best_hex'],'modeled vs archived')
                    if r['m5']:
                        ok,n=exact(prepare(inputs,vec(h)))
                        require(ok,'M5 rescue');zstar_count+=n
            wr.writerow([i,sha(row)]+[int(r[k]) for k in keys]+[name,bound,cnt,'kept_coverage' if r['m5'] else 'new'])
    require(i+1==2000,'trial count')
    (out/'modeled_only_M3b.json').write_text(json.dumps(model_hashes,indent=2,sort_keys=True)+'\n')
    return dict(sets={k:len(x) for k,x in sets.items()},pairs=intersections(sets),
        checks=dict(z0_corners=z0_count,archived_additional=zstar_count,hidden_reconstruction_corners=extra_count,
        matched_visible_star=2000-len(sets['m4']),hidden_star_ids=sorted(model_hashes)),polynomial_z0=counts,
        rescued_m5_declines=len(recovered),unchanged_m5_words=len(sets['m4']),m5_successes_using_other_words=len(sets['m5']-sets['m4']))
def ruleout(inputs):
    b,ed,r=inputs
    data=prepare(inputs,[F(0)]*len(b[0][-1]))
    D,v,s,r,z2=data
    if D<=sum(h for h,u in s):return 'invalid_denominator',None
    if 100*r*r>sq(v):return 'center_ball',None
    require(len(b)<=10,'large unresolved')
    for signs in itertools.product((-1,1),repeat=len(b)):
        m=[v[j]+sum(sg*u[j] for sg,(h,u) in zip(signs,s)) for j in range(len(v))]
        if 100*r*r>sq(m):return 'corner_ball',list(signs)
    return 'open',None
def boundary(src,out):
    batches=(src/'logs/batch512.txt').read_bytes().splitlines(keepends=True)
    answers=(src/'logs/batch512_o0.out').read_bytes().splitlines(keepends=True)
    keys=['m0','m1','m2','m3','m4','m5']
    sets={k:set() for k in keys}
    tot=collections.Counter();mode_count=collections.Counter();tier=collections.Counter()
    checks=extra=0;added=[];same=[];big=[];feasible=set()
    with (out/'boundary.jsonl').open('x') as outp:
        for i,(row,ans) in enumerate(zip(batches,answers,strict=True)):
            args=ans.decode().split()
            for k,v in zip(keys,args[:6],strict=True):
                if int(v):sets[k].add(i)
            mode=int(row.split()[3]);inp=batch(row.decode());v=vec(args[-1]);format_ok(v,mode)
            witness=dict(index=i,query_sha256=sha(row),answer_sha256=sha(ans),format=['FP64','FP32','BF16'][mode])
            data=prepare(inp,v);name,u,cnt=cert2(data)
            if u is not None and u<=0:
                category='kept' if i in sets['m5'] else 'certified_same_proposal'
                if category!='kept':same.append(i)
            else:
                require(i not in sets['m5'],'lost M5')
                category,proof=ruleout(inp)
                if category=='open':
                    tag,it,proof=vote(inp,mode,list(terms(inp)))
                    require(tag in ('dual','accept'),'unresolved')
                    witness.update(iterations=it)
                    if tag=='accept':
                        v=proof;format_ok(v,mode);data=prepare(inp,v)
                        name,u,cnt=cert2(data)
                        require(u is not None and u<=0,'search result not Gram certified')
                        category='new_vector';added.append(i)
                    else:category='dual'
                if category!='new_vector':witness['proof']=proof
            if category in ('kept','certified_same_proposal','new_vector'):
                tier[name]+=1;mode_count[witness['format']]+=1;feasible.add(i)
                witness.update(hex=encode(v),test=name,scaled_upper=u)
                if len(inp[0])<=10:
                    ok,n=exact(data)
                    require(ok,'exhaustive boundary')
                    if category=='kept':checks+=n
                    else:extra+=n
                else:big.append(i)
            tot[category]+=1;witness['outcome']=category
            outp.write(json.dumps(witness,sort_keys=True,separators=(',',':'))+'\n')
    require(len(batches)==512,'batch size')
    return dict(sets={k:len(x) for k,x in sets.items()},pairs=intersections(sets),
        outcomes=tot,certified=len(feasible),modes=mode_count,tests=tier,reused_ids=same,new_vectors=added,
        archived_m5_corners=checks,extra_corners=extra,large_proved_without_enumeration=big)
if __name__=='__main__':
    source,out=map(Path,sys.argv[1:]);verify_source(source)
    out.mkdir()
    result=dict(archive='d53b3933ee9448319974df8ed5890d2d33c6c80824113875b61a4dc5443c93ff',members=11,manifest_hashes=10,
        tolerance='1/10',native=False,real_V72='HOLD',trials=ablation(source,out),boundary=boundary(source,out))
    (out/'receipt.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
