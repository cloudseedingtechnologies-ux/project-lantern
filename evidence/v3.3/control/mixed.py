"""Exploratory page segmentation. Distinct EE3x wire format, no impact on EE33 scores."""
from fields import WIDTHS,R,check,digest,decode
from verify import G,P,N,TOP,LEAF,opt
from struct import pack,unpack_from
from collections import Counter
def code(n,c):
    # width, starting code and ceiling(13n/8)
    a,h={1:(0,2),2:(3,4),4:(8,7),8:(18,13),16:(37,26),32:(73,52)}[n]
    check(h<=c<=6*n and (c==6*n or (c-h)%2==0),'pair')
    return a+(c-h+1)//2
# Independently enumerate all legal lengths. Table used in the offline reader only.
PAIRS=[(n,c) for n in WIDTHS for c in (*range((13*n+7)//8,6*n,2),6*n)]
check(len(PAIRS)==144 and all(code(*t)==i for i,t in enumerate(PAIRS)),'code count')
def plan(rows,aligned):
    # DP over prefixes. Track total bytes, number of chunks, then prefer a longer final chunk.
    prefix=[0]
    for r in rows:
        prefix.append(prefix[-1]+(6 if len(set(r[3:]))>1 else 2*int(r[0]!=r[3])))
    best=[(0,0,0)]
    for j in range(1,33):
        candidates=[]
        for n in WIDTHS:
            if n>j or aligned and j%n:continue
            cost,t,_=best[j-n]
            size=min(n*6,((13*n+7)//8)+prefix[j]-prefix[j-n])
            candidates.append((cost+1+size,t+1,-n))
        best.append(min(candidates))
    widths=[];j=32
    while j:
        n=-best[j][-1];widths.append(n);j-=n
    return widths[::-1],best[32][0]
def shortest(rows,aligned):
    # Independent suffix prices by direct field counts. Do not use the prefix array or encoder.
    lower=[10**5]*32+[0]
    edges=0
    for i in range(31,-1,-1):
        for n in reversed(WIDTHS):
            if i+n>32 or (aligned and i%n):continue
            edges+=1
            sparse=13*n
            for t,f,c,a,b,d,e,g in rows[i:i+n]:
                if not a==b==d==e==g:sparse+=48
                elif t!=a:sparse+=16
            price=1+min((sparse+7)//8,n*6)
            lower[i]=min(lower[i],price+lower[i+n])
    check(edges==(63 if aligned else 135),'work')
    return lower
def chunk(raw,n):
    base=0;extra=bytearray()
    for j in range(n):
        t=int.from_bytes(raw[6*j:6*j+6],'big')
        base=8192*base+t//(1<<35)
        p=[t//(128**k)%128 for k in range(4,-1,-1)]
        if min(p)!=max(p):extra.extend([128+j,*p])
        elif p[0]!=t>>41:extra.extend([j,p[0]])
    b=base.to_bytes((13*n+7)//8,'big')+extra
    data=bytes(b) if len(b)<len(raw) else raw
    return bytes([code(n,len(data))])+data
def encode(raw,groups,seed,aligned):
    pages=[]
    for j,group in enumerate(groups):
        ns,expected=plan(group,aligned)
        i=192*j;b=bytearray()
        for n in ns:
            b.extend(chunk(raw[i:i+6*n],n));i+=6*n
        check(expected==len(b) and i==192*(j+1),'plan emitted')
        pages.append(bytes(b))
    top=bytearray(pack('>4sBBH32s32s',b'EE3x',1,1 if aligned else 2,G,digest(raw),seed))
    blocks=bytearray()
    for j in range(0,P,8):
        body=bytearray();leaf=bytearray()
        for page in pages[j:j+8]:
            body+=page;leaf.extend(pack('>H32s',len(body),digest(page)))
        blocks+=leaf;blocks+=body
        top.extend(pack('>I32s',len(blocks),digest(leaf)))
    return bytes(top+blocks),digest(top)
def packet_check(w,pin,groups,prices,identity,seed,aligned):
    check(w[:8]==b'EE3x\x01'+bytes([2-int(aligned),0,G]),'experiment policy')
    check(w[8:40]==identity and w[40:72]==seed and digest(w[:TOP])==pin,'source and seed')
    c=Counter();pagesizes=[];i=TOP
    for g in range(G):
        stop,leaf_hash=unpack_from('>I32s',w,72+36*g)
        check(digest(w[i:i+LEAF])==leaf_hash,'leaf')
        a=i+LEAF;start=a
        for j in range(8):
            end,h=unpack_from('>H32s',w,i+34*j)
            part=w[start:a+end];start=a+end
            check(digest(part)==h,'chunk')
            idx=8*g+j
            shortest_path=shortest(groups[idx],aligned)
            check(shortest_path[0]==len(part),'optimality')
            gap=prices[idx][opt(prices[idx])][0]-len(part)
            check(gap>=0,'no regret')
            c['smaller_pages']+=int(gap>0)
            c['bytes_saved']+=gap
            pagesizes.append(len(part))
            k=0;rows=[];widths=set()
            while k<len(part):
                check(part[k]<144,'descriptor')
                n,size=PAIRS[part[k]]
                u=len(rows)
                check(u+n<=32 and (not aligned or u%n==0),'geometry')
                check(shortest_path[u]==1+size+shortest_path[u+n],'optimal edge')
                widths.add(n)
                rows.extend(decode(part[k+1:k+1+size],n))
                c['descriptor_bytes']+=1
                c['payload_bytes']+=size
                c['w'+str(n)]+=1
                k+=1+size
            check(k==len(part) and rows==groups[idx],'body')
            c['mixed_pages']+=int(len(widths)>1)
        i=TOP+stop
        check(start==i,'group end')
    check(len(w)==i==TOP+LEAF*G+c['descriptor_bytes']+c['payload_bytes'],'length')
    c.update(dict(wire_bytes=len(w),page_min=min(pagesizes),page_max=max(pagesizes),
        examined_chunks=P*(63 if aligned else 135),emit_chunks=c['descriptor_bytes'],
        archive_hashes=1+P+G,compared_fields=8*N))
    return dict(c),pagesizes
def experiment(raw,seed,groups,prices,save):
    x=(1,0,True,1,1,1,1,1);y=(1,1,True,1,2,3,4,5);z=(1,2,False,3,3,3,3,3)
    example=[x]+5*[y]+26*[z]
    from verify import costs
    check(min(u[0] for u in costs(example).values())==135,"uniform example")
    for a,t in ((True,134),(False,133)):
        check(plan(example,a)[1]==shortest(example,a)[0]==t,"mixed example")
    summary={};before=None
    for aligned,name in [(True,'dyadic'),(False,'unrestricted')]:
        w,pin=encode(raw,groups,seed,aligned)
        path=R/(name+'.bin')
        if save:
            with path.open('xb')as f:f.write(w)
        saved=path.read_bytes()
        check(saved==w,'stored packet')
        info,now=packet_check(saved,pin,groups,prices,digest(raw),seed,aligned)
        if before is not None:check(all(x<=y for x,y in zip(now,before,strict=True)),'nesting')
        before=now
        summary[name]=dict(**info,root=pin.hex(),sha256=digest(w).hex())
    return summary
