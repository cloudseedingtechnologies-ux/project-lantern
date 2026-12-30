from frames import *
def run(setup,events,policy,w,method,flow,save=None):
    top,body,raw=setup
    b=w+1
    queues=16*b+192+128
    fixed=len(top)+1024+192+24+queues
    a=Frames(top,body,policy,(LIMIT-fixed)//18)
    c=a.c
    c['reserved'],c['queue'],c['cells']=fixed+a.cells*18,queues,a.cells
    q=[];free=0;active=0;shift=0;pg=gr=0;seal=0;fire=0;busy=0
    # Observations and ground truth below are outside the server.
    out={};stamps=[];back=[];lat=[];log=[];pages=Counter();byblock=Counter()
    def cost(n,p,g):
        return 1+10*n if method=='count' else 1+2*n+8*p.bit_count()
    def launch(start):
        nonlocal q,free,pg,gr,active,busy
        n=len(q);by={}
        need(free<=start and 0<n<=b,'service overlap')
        for i,orig,t,x,join in q:
            by.setdefault(x//32,[]).append((i,x))
        a.cost=1+2*n;last=None;dest={}
        for j in sorted(by):
            block,last=a.page(j,last)
            for i,x in by[j]:
                a0=8*(x%32)
                y=block[a0:a0+8];need(y==raw[8*x:8*x+8],'wrong row')
                dest[i]=y
        need(a.cost<=cost(n,pg,gr),'envelope')
        free=start+a.cost;busy+=a.cost;active=n
        c['batches']+=1;c['probes']+=len(by);c['max_batch']=max(c['max_batch'],n)
        c['min_slack']=min(c.get('min_slack',D),D+q[0][2]-free)
        for i,orig,t,x,join in q:
            need(free<=t+D and join<=start,'late')
            out[i]=(orig,t,x,join,start,free,0,dest[i])
        q=[];pg=gr=0
    def advance(t):
        if q and fire<=t:launch(fire)
    for i,(orig,x) in enumerate(events):
        offer=orig+shift
        t=offer+1
        advance(t)
        retry=0
        while True:
            p=pg|(1<<(x//32));g=gr|(1<<(x//256))
            n=len(q)+1
            oldest=q[0][2] if q else offer
            seal=oldest+D-cost(n,p,g)
            if n<=b and max(t,free)<=seal:
                q.append((i,orig,offer,x,t));pg=p;gr=g
                # adapt uses observed arrival density. Cap dwell at 384 us in
                # regular traffic and open the whole window once the queue is dense.
                cut=seal
                if method=='adapt' and (n==1 or t-oldest>10*(n-1)+1):
                    cut=min(cut,oldest+384)
                if method=='adapt' and n>=12 and p.bit_count()*2<=n:cut=t
                if method=='work' or n==b:cut=t
                fire=max(t,free,cut)
                need(fire<=seal,'reserved')
                c['peak']=max(c['peak'],n+(active if t<free else 0))
                advance(t)
                break
            if q and free<=t:
                launch(t)
                continue
            if flow=='pace' and not retry and free>t:
                # Producer retains this one request. Close pending at next release.
                retry=1;c['retry']+=1
                release=free
                if q:launch(release)
                shift+=release+1-t;t=release+1
                advance(t)
                continue
            reason=1 if n>b else 2
            c['full' if reason==1 else 'guard']+=1
            out[i]=(orig,offer,x,t,t,t,reason,b'')
            break
        c['peak_source']=max(c['peak_source'],int(bool(retry)))
    if q:launch(max(free,t))
    end=max(free,t)
    need(len(out)==len(events) and c['peak']<=2*b,'conservation')
    # Index-sorted receipts permit independent checks of response order, accounting
    # and original versus paced latency. Drops are explicit and carry no word.
    h=hashlib.sha256();ready=0;last_offer=-1;last_dec=-1
    for i in range(len(out)):
        orig,offer,x,join,start,done,code,y=out[i]
        need((orig,x)==events[i] and offer>=orig and offer>=last_dec and offer>last_offer,'release')
        last_dec=join;last_offer=offer
        if not code:
            need(ready<=done and offer<join<=start<done,'FIFO')
            ready=done
            lat.append(done-offer);back.append(done-orig);stamps.append(start-offer)
            byblock[i//256]+=1
            verdict=W._read(int.from_bytes(y,'little'))[0]
            c[verdict]+=1
            if done<=orig+D:c['original_'+verdict]+=1
        rec=struct.pack('>IIHIIIB8s',orig,offer,x,join,start,done,code,y)
        h.update(rec)
        if save is not None:save.extend(rec)
    ok=len(lat);m=len(events)
    need(m==ok+c['full']+c['guard'] and c['peak_cells']<=a.cells and c['reserved']<=LIMIT,'capacity')
    need(c['probes']==c['page_hits']+c['page_reads'] and busy<=end,'work')
    c.update(offered=m,on_time=ok,declined=m-ok,original_on_time=sum(x<=D for x in back),
        deadline_miss=sum(x>D for x in lat),ingress=m+c['retry'],paused=shift,
        last_original=events[-1][0],last_offer=offer,end=end,service=busy,
        external=len(top)+c['directory_bytes']+c['page_bytes'],opening=len(top),
        hashes=c['probes'],output=ok*8,
        worst=max(lat),p50=pc(lat,50),p95=pc(lat,95),p99=pc(lat,99),max_wait=max(stamps),
        worst_original=max(back),min_block=min(byblock[k] for k in range((m+255)//256)),
        goodput_per_s=round(ok*1000000/end,3))
    c['yes_per_s']=round(c['YES']*1e6/end,3)
    need(c['YES']+c['IMPOSSIBLE']==ok and not c['HOLD'],'verdict')
    return c,h.hexdigest()


def pc(x,k):
    return sorted(x)[(len(x)*k-1)//100] if x else 0
