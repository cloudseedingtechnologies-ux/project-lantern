"""Deterministic pricing on identical inputs. Include staging, snapshots and representation trials."""
from pathlib import Path
import csv,sys,hashlib,json,io,collections,struct
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import meter32 as M,core as L,adapt as A
from core import B,S,T,need,C,h
from collections import Counter,defaultdict
import size_tree as tree
def records(path):return list(csv.DictReader((R/path).read_text().splitlines()))
def add(t,k,v):
    if k.startswith('peak_'):t[k]=max(t[k],v)
    else:t[k]+=v
def run():
    M.pins()
    need(json.loads((R/'numerical.json').read_text())['issues']==[],'numerical mismatch')
    setups={(r['raw'],r['method']):r for r in records('setup.csv')}
    cc={(r['raw'],r['method'],int(r['q'])):r for r in records('calls.csv')}
    labels=M.truth()
    snapshots=bytearray()
    log=[];tot=defaultdict(Counter);grid=[];regs=[]
    for name,fam,raw,order in L.cases():
        uid=h(raw);u=bytes.fromhex(uid)
        for m in L.methods:
            s=setups[uid,m]
            pk=L.seal(raw,m);need(h(pk)==s['aug'],'seal')
            for mode,qs in L.schedules(order):
                cache=A.Flat(u,1,'flat',m);known={}
                a=Counter(setup=int(s['setup']),setup_div=int(s['setup_div']),radix=int(s['radix']),original=20480,
                    raw_hash_pass=20480,packet=15872,side=3084,used_summary=int(s['bytes_used']),seal_public=83*int(s['public_reads']),
                    stage_write=76,hash_input=20480+44,hashes=2,raw_opens=0)
                full=Counter()
                for n,q in enumerate(qs,1):
                    r=cc[uid,m,q]
                    mr=0
                    def call(j):
                        nonlocal mr
                        need(j==q and j not in known,'prefetch')
                        ans=L.result(pk,m,j)
                        need(ans==labels[uid,j] and int(r['eligible'])==1,'miss')
                        known[j]=ans;mr+=1
                        return ans
                    old=len(cache.image)
                    val,_=cache.step(q,call)
                    need(val==labels[uid,q]and mr<=1,'live')
                    new=len(cache.image)
                    need(new==44+(60*len(known)+7)//8,'rank width')
                    a.update(requests=1,misses=mr,hits=1-mr,stage_read=old+32+44+(old-44 if mr else 8),
                        stage_write=mr*(new+32),hash_input=old+mr*new,hashes=1+mr,
                        cache_read_records=1,cache_write_records=mr,stage_reopened=mr)
                    a['peak_staging']=max(a['peak_staging'],new+32)
                    credit=int(r['credits'])+int(r['extra'])
                    src=int(r['pages'])+int(r['extra_pages'])
                    rom=int(r['rom_bytes'])+int(r['extra_rom'])
                    full.update(nocache_calls=credit,nocache_read=512*src+rom,nocache_div=int(r['div']),nocache_tries=int(r['attempts']))
                    if mr:
                        for k in ('credits','extra','pages','extra_pages','rom_bytes','extra_rom','attempts','div','op_wide','diag_wide'):a[k]+=int(r[k])
                        a['peak_charge']=max(a['peak_charge'],credit)
                        a['peak_source']=max(a['peak_source'],src)
                        a['peak_with_cache']=max(a['peak_with_cache'],src+2)
                        a['over_with_cache']+=int(src+2>15)
                    if n not in C.SIZES:continue
                    base=dict(name=name,raw=uid,method=m,order=mode,horizon=n)
                    arr={};stats={}
                    for b in C.SIZES:
                        obj,t=A.export(cache,b,m,u)
                        need(obj.all()==known,'width')
                        arr[b]=len(obj.image)+32
                        stats[b]=(obj.root,t)
                    flat=new+32
                    if m==S:grid.append(dict(**base,flat=flat,**{'b'+str(k):v for k,v in arr.items()}))
                    w3=min((8,16,32),key=arr.get);w6=min(C.SIZES,key=arr.get)
                    y={0:flat,**arr}
                    methods=[('three',(8,16,32)),('six',C.SIZES)]
                    if m==S:methods.append(('fold',C.SIZES))
                    for label,widths in methods:
                        if label=='fold':
                            obj,z=tree.select(cache,u)
                            need(z==y and obj.image+obj.root==materialized,'exact length tree')
                            w=min(z,key=z.get);size=z[w];used=len(known)
                            widths=(w,) if w else ()
                            writes=size if w else 0
                            reads=(1+len(widths))*flat+writes
                            t=stats[w][1] if w else 0
                            nh=1+4*len(widths)
                            sha=flat-32+(flat-32+obj.base+2*(size-32) if w else 0)
                            live=flat+writes
                        else:
                            obj,x=A.choose(cache,m,u,widths)
                            w,size,reads,writes,sha,nh,t,live,used=x
                            if label=='six':materialized=obj.image+obj.root
                        need(w==min((0,)+widths,key=y.get)and size==y[w] and used==len(known),'selection')
                        need(t==sum(stats[k][1]for k in widths)and writes==sum(arr[k]for k in widths),'trials')
                        need(reads==(1+len(widths))*flat+writes and nh==1+4*len(widths),'cost')
                        need((obj.root==stats[w][0] if w else obj.root==cache.root),'selected digest')
                        if label=='three':shortcut=h(obj.image+obj.root)
                        if label=='fold':
                            saved=obj.image+obj.root
                            if m==S:
                                offset=len(snapshots)
                                snapshots+=struct.pack('<H',size)+saved
                                log.append(dict(**base,width=w,length=size,offset=offset,sha256=h(saved),three_sha256=shortcut))
                        r1=dict(**a,**full,streams=1,live=used,staged=flat,final=size,indexed=(arr[w3] if label=='three'else arr[w6]),
                            fold_nodes=63*int(label=='fold'),fold_edges=(used-1)*int(label=='fold'),flat_escape=int(w==0),peak_export=live,export_read=reads,export_write=writes,export_hash_input=sha,export_hashes=nh,
                            format_trials=t,export_attempts=len(widths),directory_final=(96//w if w else 0),
                            regret_indexed=arr[w3]-arr[w6],miss_indexed=int(arr[w3]>arr[w6]),
                            regret=min(flat,arr[w3])-min(flat,arr[w6]),miss_adaptive=int(min(flat,arr[w3])>min(flat,arr[w6])))
                        for k in (0,)+C.SIZES:r1['chosen_'+str(k)]=int(w==k)
                        dest=tot[m,mode,n,label]
                        for k,cnt in r1.items():add(dest,k,cnt)
                        if label=='three'and m==S and (r1['miss_indexed']or r1['miss_adaptive']):
                            regs.append(dict(**base,flat=flat,w3=w3,w6=w6,indexed_diff=r1['regret_indexed'],adaptive_diff=r1['regret']))
    summary=[]
    ref=json.loads((R/'check/result.json').read_text())['prefix_with_init']
    for (m,o,n,p),a in sorted(tot.items()):
        a['init']=1316;a['init_div']=50
        a['cold']=1316+a['setup']+a['credits']+a['extra'];a['cold_nocache']=1316+a['setup']+a['nocache_calls']
        a['price_plus_radix2']=a['cold']+2*a['radix']
        a['total_div']=50+a['setup_div']+a['div']
        a['all_div_nocache']=50+a['setup_div']+a['nocache_div']
        a['source_read']=(a['pages']+a['extra_pages'])*512+a['rom_bytes']+a['extra_rom']
        a['start_bytes']=1328+a['original']+a['raw_hash_pass']+a['packet']+a['seal_public']
        a['local_bytes']=a['start_bytes']+a['source_read']+a['stage_read']+a['stage_write']+a['export_read']+a['export_write']
        a['local_nocache']=a['start_bytes']+a['nocache_read']
        a['transfer_with_sink']=a['local_bytes']+a['final']
        a['charged_with_page_rounding']=a['local_bytes']-a['stage_read']-a['stage_write']+512*(a['cache_read_records']+a['cache_write_records']+a['streams'])
        if o=='draw':need(a['cold']==ref[m][n-1],'external price')
        need(a['streams']==96 and a['misses']==a['live'] and a['requests']==n*96,'population')
        summary.append(dict(method=m,order=o,horizon=n,search=p,**dict(sorted(a.items()))))
    need(len(grid)==len(log)==2304 and len(summary)==168,'coverage')
    M.commit({'costs.csv':M.table(summary),'sizes.csv':M.table(grid),'regret.json':M.dump(regs),
              'strand.bin':bytes(snapshots),'snapshots.csv':M.table(log)})
if __name__=='__main__':run()
