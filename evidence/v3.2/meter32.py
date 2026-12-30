"""Run the frozen numerical arms. Offline measurement, bounds and controls."""
from pathlib import Path
import collections,hashlib,sys,json,io,gzip,csv,runpy
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import core as L
from core import B,S,T,need,h,methods
def pins():
    d=json.loads((R/'draw.json').read_bytes())
    need(h((R/'draw.json').read_bytes())=='60d69e68d7c6e12021a3b5e08c03eca513b123efabd0720bcc88e3efad1f3b02','seed')
    b=(R/'freeze.json').read_bytes()
    need(h(b)==d['freeze']=='2003d3fd806e712e7711b0c2feb56278c38a0d581cc25dd9655dda01868918d9','freeze')
    for n,d in json.loads(b).items():need(h((R/n).read_bytes())==d,n)
def table(rows):
    b=io.StringIO()
    w=csv.DictWriter(b,rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
    return b.getvalue().encode()
def dump(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def commit(files):
    for n,b in files.items():
        if sys.argv[1:]==['--create']:
            with (R/n).open('xb')as f:f.write(b)
        need((R/n).read_bytes()==b,n)
        print('PASS',n,len(b),flush=True)
def truth():
    a={}
    for v in csv.DictReader((R/'fresh/truth.csv').read_text().splitlines()):
        key=(v['raw'],int(v['q']))
        need(key not in a,'duplicate')
        a[key]=(v['verdict'],tuple(int(z,16) for z in v['words'].split()) if v['words'] else None)
    need(len(a)==3072,'truth')
    return a
G=runpy.run_path(str(R/'fresh/second.py'))
def bound(groups,q):
    d=e=0;l=[0]*4;u=[0]*4
    for k,c,t in groups:
        a,b=G['weight'](128*abs(q)+q*k)
        d+=a*c;e+=b*c
        for j,v in enumerate(t):
            l[j]+=min(v*a,v*b);u[j]+=max(v*a,v*b)
    need(e>=d>0,'mass')
    return d,e,l,u
def run():
    pins();L.certificate()
    truth0=truth();seals=[];runs=[];errs=[];ctrl=collections.Counter()
    for name,fam,raw,order in L.cases():
        u=h(raw)
        rows=G['groups'](raw)
        bounds={q:bound(rows,q)for q in order}
        g=L.branch.relay._group(raw)
        extra=b''.join(i.to_bytes(3,'little',signed=True)for row in g for i in row[1:])
        base=dict(name=name,family=fam,raw=u)
        for m in methods:
            p,c=L.decide(raw,m);pk=L.seal(raw,m)
            need(p==L.direct(raw,m)and pk==p[:8192]+extra+p[11276:],'seal')
            need(not any(p[c['bytes_used']:]),'padding')
            fields='setup bytes_used pages radix keys ops old nodes prefix link_count reuse attempt planning mask setup_div public_reads index_fee pairs marks scans'.split()
            seals.append(dict(**base,method=m,**{k:c.get(k,0)for k in fields},packet=h(p),side=h(extra),aug=h(pk)))
            for idx,q in enumerate(order,1):
                t=L.priced(p,m,q);x,F,mask=L.box(pk,m,q)
                need(t['box']==(x,F,mask) and t['denied']==None,'meter')
                need(t['credits']==sum(t['units'][j]*v for j,v in L.gate.PRICE.items()),'price')
                d,e,lo,hi=bounds[q]
                bad=[]
                for j,v in enumerate(x):
                    if not ((lo[j]<<F)>=max((v-2)*d,(v-2)*e) and (hi[j]<<F)<=min((v+2)*d,(v+2)*e)):bad.append(j)
                    need(bool(mask>>j&1)==all(r[j]==0 for k,cnt,r in rows),'mask')
                label=truth0[u,q]
                a,words=L.result(pk,m,q)
                v=L.gate.Meter(24576)
                if t['outcome']=='IMPOSSIBLE':
                    try:need(L.diagnostic(x,F,mask,pk,q,v)==words,'diagnostic')
                    except ArithmeticError:need(a=='HOLD','uncertain diagnostic')
                need(t['words']==(words if a=='YES'else()),'delivery')
                need((a==t['outcome']or a=='HOLD'),'route')
                cost=v.credits+t['credits'];pages=7*v.units['rom']+t['pages']
                eligible=cost<=24576 and pages<=15 and t['attempts']<=10
                if (a,words)!=label or bad or not eligible:
                    errs.append(dict(name=name,q=q,method=m,raw=u,actual=(a,words),reference=label,bad=bad,price=cost,pages=pages))
                if idx==1:
                    need(L.priced(p,m,q,t['credits'])==t,'exact cap')
                    ctrl['exact']+=1
                    for cap in (0,t['credits']-1):
                        z=L.priced(p,m,q,cap)
                        need(z['denied']and z['outcome']=='HOLD'and not z['words'] and z['credits']<=cap,'short budget')
                        ctrl['denials']+=1;ctrl['denial_work']+=z['credits']
                        ctrl['denial_pages']+=z['pages'];ctrl['denial_rom']+=z['rom_bytes']
                runs.append(dict(**base,method=m,q=q,position=idx,**{k:t[k]for k in 'stage route credits pre core pages rom_bytes attempts'.split()},
                    div=t['units']['FloorDiv'],extra=v.credits,extra_pages=7*v.units['rom'],extra_rom=83*v.units['rom'],peak=max(t['peak_result'],v.width),mult=max(t['peak_multiplier'],v.mul_width),
                    result=a,words=' '.join('%04x'%w for w in words or ()),eligible=int(eligible),bounds_bad=len(bad),F=F,box_digest=h(str((x,F,mask)).encode()),
                    **{'op_'+j:t['units'][j]for j in L.gate.PRICE},**{'diag_'+j:v.units[j]for j in L.gate.PRICE}))
    need(len(runs)==9216,'meter coverage')
    out=dict(seals=len(seals),calls=len(runs),coords=len(runs)*4,controls=ctrl,issues=errs,
       states=collections.Counter(t['result'] for t in runs),max_total=max(t['credits']+t['extra']for t in runs),max_read=max(t['pages']+t['extra_pages']for t in runs))
    commit({'setup.csv':table(seals),'calls.csv':table(runs),'numerical.json':dump(out)})
if __name__=='__main__':run()
