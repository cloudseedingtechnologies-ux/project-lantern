"""Independent, deterministic setup review of the frozen scalar readers."""
from pathlib import Path
import sys,hashlib,csv,io,json,lzma,struct
from collections import Counter
from functools import lru_cache
H=Path(__file__).resolve().parent
N=H.parent/'near'
sys.path[:0]=[str(H),str(N/'relay_cost')]
def sha(b):return hashlib.sha256(b).hexdigest()
def need(test,*where):
    if not test:raise ArithmeticError(where)
def read_pin(name,digest):
    data=(N/name).read_bytes()
    need(sha(data)==digest,'pin',name)
    return data
read_pin('relay_cost/cost.py','7c7c9428c1017b40136ed23dfb0f147d79bb885f97a2c3136d8c28a07b749018')
read_pin('factor/relay.py','376c2195e68a3d88798bf30710f8e9f1384f06eae822020b2554241078a69947')
side=read_pin('midpoint/side.py','e183bba07c43f2d4f77d5772ef467af1ed7061bee14585cddb988d490d5e6e54')
zero=read_pin('zero/zero102.py','5875c78cca81c966c282a0da4e1512ea8d4cdbba05bc5822024b5a12762ef9af')
import cost,probe
observe=probe.compile_helpers(side,zero,cost.PRICE)
PARENT=dict(mix='Mix',ctrl='Controls',trial='Trial',grid='Grid',**{x:x for x in 'Witness Low Marked Again Higher Apex'.split()})
OTHER='Four All Seal SealGrid Relay RelayGrid Side Fixed'.split()

def ceilings():
    need({cost._cost(cost._walk(m)[0])for m in range(1,17)}=={9473},'walk')
    walk=9473+257+30*257+20
    side_per=4*20+4*(6+3+1+257+6*257+39)+walk
    sign_per=9+4*5+3*(4+12+3)+walk
    prefix=20480+10240+1041+1309+96+32768+256+1280+5+16*(32*128+10)+32*12
    base=prefix+32*(walk+220)
    need(base==699315,'base')
    scratch=sum(cost.memory(128,True).values())
    need(scratch==65022,'memory')
    return dict(base=base,scratch=scratch,high_walk=walk,side_increment_per_ordinary=side_per,
        sign_increment_per_ordinary=sign_per,side=prefix+32*(36+side_per),
        zero=prefix+32*(36+side_per+sign_per),max_multiplier_bits=351,max_result_bits=991)
MAX=ceilings()
def wide(x):return int(x.bit_length()>511)
def high(g,q):
    # Independent dot product using precomputed limb pairs from the base cost audit.
    # Charge a fresh full walk every time the production algorithm requests one.
    rows=cost._walk(abs(q))[1]
    a,b=[0]*5,[0]*5
    count=0
    for j,t in enumerate(g):
        if not t[0]:continue
        count+=1
        u,v=rows[j if q>0 else 256-j]
        for l,n in enumerate(t):
            a[l]+=u*n
            b[l]+=v*n
    extra=2815+sum(wide(x<<328)for x in a)
    amount=9473+257+30*count+10+2*(extra-2815)
    return [(x<<328)+y for x,y in zip(a,b,strict=True)],amount,extra

def midpoint(g,q,d,num,xs):
    result=list(xs)
    fees=Counter();w=0
    high_rows=None
    counts=[0]*7
    for j,(v,x)in enumerate(zip(num,xs,strict=True)):
        t=(abs(x)+(1<<100))>>101
        fees['scan']+=6  # through first test and caller truth check
        if t<=0:continue
        fees['scan']+=2
        if t>=1<<134:continue
        fees['scan']+=4
        if abs(abs(x)-(t<<101))>1:continue
        fees['scan']+=8
        unit=1<<max(0,t.bit_length()-9)
        if t%(2*unit)!=unit:continue
        counts[0]+=1
        fees['resolve']+=9
        delta=abs(v)*(1<<127)-t*d
        sign=1 if v>=0 else -1
        if abs(delta)>(d>>109):
            flags=1 if delta>0 else -1
            fees['resolve']+=3
            counts[1]+=1
        else:
            fees['resolve']+=1
            tie=(delta==0)
            if tie:
                for row in g:
                    fees['same']+=1
                    if row[0]:
                        fees['same']+=6
                        if sign*row[j+1]*(1<<127)!=t*row[0]:
                            tie=False
                            break
            if tie:
                flags=0;counts[2]+=1
            else:
                if high_rows is None:
                    high_rows,n,r=high(g,q)
                    counts[3]+=1;fees['walk']+=n;w+=r
                mass=high_rows[0];s=abs(high_rows[j+1])
                gap=(s<<127)-t*mass
                # D always has at least 668 bits. The product t*(D//2^328)
                # uses at most 485 bits. Two D splits and the recomposed sum
                # and difference are wide. abs(N) and its shift depend on N.
                need(mass.bit_length()>=668 and (t*(mass>>328)).bit_length()<=485,'upper')
                units=4+2*wide(s)+1+wide(gap)+int(wide(gap)or wide(mass>>512))
                w+=units
                fees['resolve']+=11+3+2*units
                if abs(gap)<=(mass>>512):
                    counts[5]+=1
                    continue
                flags=1 if gap>0 else -1
                fees['resolve']+=1+2*wide(gap);w+=wide(gap)
                counts[4]+=1
        fees['resolve']+=4
        result[j]=sign*((t<<101)+flags)
        counts[6]+=int(result[j]!=x)
    return tuple(result),fees,w,tuple(counts)

def signed(g,q,d,num,xs,mask):
    result=list(xs);fees=Counter(scan=9);w=0
    counts=[0]*6
    high_rows=None
    if max(map(abs,xs))>=15<<102:
        for j,(v,x)in enumerate(zip(num,xs,strict=True)):
            fees['scan']+=3
            if mask>>j&1:continue
            fees['scan']+=2
            if abs(x)>1:continue
            counts[0]+=1
            fees['resolve']+=4
            if abs(v)*(1<<126)>d>>110:
                counts[1]+=1
            else:
                if high_rows is None:
                    high_rows,n,r=high(g,q)
                    counts[2]+=1;fees['walk']+=n;w+=r
                v=high_rows[j+1];d2=high_rows[0]
                r=2*wide(v)+1+int(wide(v<<126)or wide(d2>>513))
                fees['resolve']+=4+2*r;w+=r
                if abs(v)*(1<<126)<=d2>>513:
                    counts[4]+=1
                    continue
                counts[3]+=1
            fees['resolve']+=1+2*wide(v);w+=wide(v)
            result[j]=1 if v>0 else -1
            counts[5]+=int(result[j]!=x)
    return tuple(result),fees,w,tuple(counts)

def charge(g,q,d,num,xs,mask):
    a=midpoint(g,q,d,num,xs)
    b=signed(g,q,d,num,a[0],mask)
    obs=observe(g,cost._step(abs(q)),1 if q>0 else -1,d,num,mask)
    for name,observed,analytical,limit in zip(('side','zero'),obs,(a,b),
                 (MAX['side_increment_per_ordinary'],MAX['sign_increment_per_ordinary']),strict=True):
        centers,ledger,wide_ops,counts=analytical
        observed_centers,(amount,wide2,mul,maxlen),trace=observed
        need(centers==observed_centers and counts==trace,'fields',q,name)
        need((sum(ledger.values()),wide_ops)==(amount,wide2),'charge',q,name,ledger,wide_ops,observed[1],counts)
        need(amount<=limit and mul<=351 and maxlen<=991,'ceiling',name)
    return a,b,obs

def group(raw):
    g=[[0]*5 for _ in range(257)]
    for k,a,b,c,d in struct.iter_unpack('<5h',raw):
        row=g[k+128]
        for i,v in enumerate((1,a,b,c,d)):row[i]+=v
    return g

def check_fields(data,q,mask,marked,expected):
    index=(abs(q)-1)*512+256*(q>0)
    need(data[index:index+2]==bytes((mask,marked)),'prefix',q)
    actual=tuple(int.from_bytes(data[index+j:index+j+63],'little',signed=True)
                 for j in (2,65,128,191))
    need(actual==expected,'fields',q)
    need(data[index+254:index+256]==bytes(2),'padding')

def aggregate(raw,three,final):
    b=cost.measure(raw)
    mask=b['mask']
    g=group(raw)
    g1={i-128:x for i,x in enumerate(g)if x[0]}
    vals=Counter()
    cs=[0]*7;cz=[0]*6
    mul=maxlen=0
    marked=[]
    need(len(three)==3*15872 and len(final)==15872,'packets')
    left=three[:15872]
    middle=three[-15872:]
    for pk in [left,middle,final]:
        need(pk[8192:]==bytes(7680),'unused')
    for m in range(1,17):
        for q in (-m,m):
            if mask==15:
                for pk in [left,middle,final]:check_fields(pk,q,15,False,(0,0,0,0))
                continue
            if q in b['marked_queries']:
                marked.append(q)
                _,xx=cost._refine(g1,q)
                for pk in [left,middle,final]:check_fields(pk,q,mask,True,xx)
                continue
            v=[0]*5
            for k,row in g1.items():
                w=2*cost._low(k*q)
                for i,y in enumerate(row):v[i]+=y*w
            d,num=v[0],v[1:]
            x=tuple((y<<228)//d for y in num)
            check_fields(left,q,mask,False,x)
            a,z,obs=charge(g,q,d,num,x,mask)
            for kind,item,seen,counts,packet in [('side',a,obs[0],cs,middle),('sign',z,obs[1],cz,final)]:
                check_fields(packet,q,mask,False,item[0])
                for j,v in enumerate(item[3]):counts[j]+=v
                vals.update({kind+'_'+k:v for k,v in item[1].items()})
                vals[kind+'_wide']+=item[2]
                mul,maxlen=max(mul,seen[1][2]),max(maxlen,seen[1][3])
            vals['side_extra']+=sum(a[1].values())
            vals['sign_extra']+=sum(z[1].values())
            vals['double_walks']+=int(bool(a[3][3]and z[3][2]))
    need(marked==b['marked_queries'],'marked')
    side_total=b['credits']+vals['side_extra']
    zero_total=side_total+vals['sign_extra']
    need(side_total<=MAX['side']and zero_total<=MAX['zero'],'setup')
    diag=dict(keys=b['keys'],pairs=b['pairs'],mask=mask,marked_addresses=b['marks'],
              marked_lanes=b['marks']*(4-mask.bit_count()),ordinary_scans=0 if mask==15 else 32-b['marks'],
              base=b['credits'],side=side_total,zero=zero_total,base_scratch_ceiling=b['scratch_upper'],
              side_walks=cs[3],sign_walks=cz[2],extra_max_multiplier=mul,extra_max_result=maxlen)
    fields='side_extra side_scan side_resolve side_same side_walk side_wide sign_extra sign_scan sign_resolve sign_walk sign_wide double_walks'.split()
    diag.update({k:vals[k]for k in fields})
    return diag,cs,cz
def csvdata(f):
    with f.open(newline='')as a:return list(csv.DictReader(a))
def from_panel(base,aux,t,cache):
    d=base/('ad'+PARENT[t])if t in PARENT else aux/('ad'+t)
    z=aux/('z'+t);w=aux/('w'+t)
    items=json.loads((d/'streams.json').read_bytes())
    g1=csvdata(z/'geometry.csv');g2=csvdata(w/'geometry.csv')
    with lzma.open(d/'streams.xz')as raws,lzma.open(z/'packets.xz')as prev,lzma.open(w/'packets.xz')as latest:
        for item,a,b in zip(items,g1,g2,strict=True):
            raw=raws.read(20480)
            three=prev.read(3*15872)
            final=latest.read(15872)
            h=sha(raw)
            need(h==item['raw']==a['raw']==b['raw']and sha(final)==b['tree'],'key',t)
            need(all(item[k]==a[k]==b[k]for k in ('panel','name','family')),'identity',t)
            sig=h,sha(three),b['tree']
            if sig not in cache:cache[sig]=aggregate(raw,three,final)
            out,cs,cz=cache[sig]
            for x,c,names in [(a,cs,'contacts by_low ties walks by_high unproved_contacts changed'),
                              (b,cz,'sign_checks by_low walks by_high unknown_checked changes')]:
                need([int(x[k])for k in names.split()]==c,'geometry',t,item['name'],c)
                need(out['keys']==int(x['keys'])and out['mask']==int(x['mask']),'counts')
            need([out[k]for k in ('base','base_scratch_ceiling','pairs','marked_addresses','marked_lanes')]==
                  [int(b[k])for k in ('base_setup','base_scratch','pairs','marks')]+[int(a['marks'])],'base')
            yield dict(tag=t,panel=item['panel'],name=item['name'],family=item['family'],raw=h,queries=len(item['queries']),**out)
        need(not raws.read(1)and not prev.read(1)and not latest.read(1),'end')
def summarize(rows):
    totals='base side zero queries ordinary_scans marked_addresses marked_lanes side_extra side_scan side_resolve side_same side_walk side_walks sign_extra sign_scan sign_resolve sign_walk sign_walks double_walks'.split()
    peaks='side zero side_extra sign_extra base_scratch_ceiling extra_max_multiplier extra_max_result'.split()
    return dict(streams=len(rows),sums={k:sum(r[k]for r in rows)for k in totals},
                peaks={k:max(r[k]for r in rows)for k in peaks})
def main(base,d,emit=False):
    need(__debug__,'assertions required')
    cache={}
    rows=[]
    panels={}
    for t in [*PARENT,*OTHER]:
        series=list(from_panel(base,d,t,cache))
        panels[t]=summarize(series)
        rows.extend(series)
    unique={}
    for r in rows:
        if r['tag']!='Fixed':unique[r['raw']]=r
    out=io.StringIO(newline='')
    doc=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    doc.writeheader();doc.writerows(rows)
    data=out.getvalue().encode()
    if emit:
        with (H/'setup.csv').open('xb')as f:f.write(data)
    need(data==(H/'setup.csv').read_bytes(),'changed CSV')
    r=dict(status='PASS',ceilings=MAX,local_input_init=7,panels=panels,all_occurrences=summarize(rows),
           unique_main_raw=summarize(list(unique.values())),unique_raw_packets=len(cache),
           csv_sha256=sha(data),note='Setup per physical stream. Queries count only describes the supplied metadata. Unique stream query counts use last occurrence. No online charges included.')
    print(json.dumps(r,sort_keys=True,indent=2))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path);p.add_argument('new',type=Path)
    p.add_argument('--initial-csv',action='store_true',help='initial authoring only, never overwrites')
    a=p.parse_args();main(a.base,a.new,a.initial_csv)
