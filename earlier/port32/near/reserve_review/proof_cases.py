"""Independent raw-row enclosure checks for all available optional boxes."""
from collections import Counter
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import reserve_ref as ref
from raw_cases import rom,slim,serialize,end_of,regular_cases,check_real,hold,sha,QUERIES
import shapes, signed_search, seek_residual

KINDS=('Extra338','Reserve')


def streams():
    yield from regular_cases()
    expected=json.loads((HERE/'shapes.json').read_bytes())
    hold({str(k):list(v) for k,v in shapes.find().items()}==expected,'shape search')
    for n,shape in expected.items():
        yield 'bytes'+n,shapes.rows(shape)
    # Every |q| from 1 to 16 occurs on a physical marked node.
    for i in (17,19,21,23,25,26,28,29,30,31,33,34,35,37,39,40):
        yield 'factor'+str(i),shapes.rows((i,))
    item=json.loads((HERE/'signed.json').read_bytes())
    found=json.loads(json.dumps(signed_search.find()))
    hold(found==item,'signed control selection')
    for sign in (1,-1):
        yield 'signed'+str(sign),seek_residual.control(item['n'],[sign*x for x in item['shifts']])


def check_box(box,truth):
    c,f,r,m=box
    for i,(l,h) in enumerate(truth):
        if m>>i&1:
            hold(l<=0<=h and c[i]==0,'masked lane')
            truth[i]=(0,0)
        else:
            hold(c[i]-r<=l*(1<<f)<=h*(1<<f)<=c[i]+r,'containment')
    w,a=ref.vote(*box)
    if a=='YES':
        hold(check_real.margin(truth,w)[0]>=0,'actual words')
    if a=='IMPOSSIBLE':
        check_real.nearest(truth,w)
        hold(check_real.margin(truth,w)[1]<0,'strict exclusion')
    return w,a


def examine(k,name,data,p,prior,truth,covered,used):
    blob=serialize(data,p,k)
    packet_binding=ref.original(blob,k)
    hold(packet_binding==p,'inverse')
    boxes=ref.layout(data,blob,rom(k),k)
    hold(list(boxes)==list(QUERIES),'query domain')
    counts=Counter()
    n=p[0]&63
    m=n*(4-(p[2]&15).bit_count())
    stop=end_of(p)
    size=(min(10,(512-stop)//m) if k=='Reserve' else 1) if p!=blob else 0
    if k=='Reserve' and name.startswith('bytes'):
        hold(size==int(name[5:]),'byte coverage')
    delta=None
    grown=[]
    for q,seq in boxes.items():
        attempt=prior[q]
        hold(attempt==seq[:len(attempt)] and len(seq)<=len(attempt)+1,'prefix')
        data_q=list(truth[q])
        votes=[check_box(box,data_q)for box in seq]
        counts.update(calls=1,boxes=len(seq),coordinates=4*len(seq))
        if len(seq)>len(attempt):
            c,f,r,mask=seq[-1]
            hold(f==(338 if k=='Extra338' else 328+8*size) and r==2,'scale')
            covered[k].add(abs(q))
            used[k].add(size)
            grown.append(q)
            counts['appended']+=1
            counts['appended_vote_'+votes[-1][1]]+=1
            if q==1 and name.startswith('signed') and k=='Reserve':
                delta=c[1]-(attempt[-1][0][1]<<78)
                want=-6444215867117727 if name=='signed1' else 302231461347873160794270
                hold(delta==want,'signed residual test')
        # Guard only the old schedule. The last optional step is a separate proof.
        start=ref._s.guard(attempt)
        for j in range(start,len(seq)):
            words,verdict=votes[j]
            counts['attempts']+=1
            if j>=len(attempt):counts['retried']+=1
            if verdict!='HOLD':break
        counts[verdict]+=1
    hold(len(grown)==(n if size else 0),'coverage')
    return dict(counts=counts,packet=sha(blob),extra_bytes_per_field=size,
                endpoint=stop+size*m,marks_appended=grown,signed_delta=delta)


def main():
    dataset={}
    totals={k:Counter() for k in KINDS}
    covered={k:set() for k in KINDS}
    used={k:set() for k in KINDS}
    for name,data in streams():
        trim,p=slim(data)
        prior=ref._s.layout(data,p,rom('Extra338'))
        truth={q:check_real.target(data,q)for q in QUERIES}
        result=dict(raw=sha(data),prior=sha(p),prior_bytes=end_of(p))
        for k in KINDS:
            z=examine(k,name,data,p,prior,truth,covered,used)
            totals[k].update(z['counts'])
            result[k]=z
        dataset[name]=result
    hold(len({r['raw'] for r in dataset.values()})==len(dataset),'physical duplicates')
    hold(used['Reserve']==set(range(1,11))and used['Extra338']=={1},'all lengths')
    hold(covered['Reserve']==set(range(1,17))and covered['Extra338']=={1,2},'step coverage')
    return dict(verified=True,counts=totals,streams=len(dataset),records=dataset,
                optional_fields={k:sorted(v)for k,v in used.items()},
                marked_magnitudes={k:sorted(v)for k,v in covered.items()},
                roms={k:sha(rom(k))for k in KINDS})


if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
