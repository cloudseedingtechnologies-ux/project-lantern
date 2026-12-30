"""Synthetic normalized certificates for the 618 finite 411 inputs.
No production router, no native proof, no reinterpretation of existing evidence.
Only standard-library Python. Run with -IBS. Files read only after verifying pins.
"""
import json,os,sys,struct,zipfile,hashlib
from pathlib import Path
from fractions import Fraction as F
from collections import Counter,defaultdict
from math import ceil,floor
from functools import lru_cache

def check(x,tag):
    if not x:raise ValueError(tag)
def digest(b):return hashlib.sha256(b).hexdigest()
def read(p,h):
    b=p.read_bytes();check(digest(b)==h,'wrong pin '+p.name);return b
def write(p,b):
    with p.open('xb') as f:f.write(b)
    check(p.read_bytes()==b,'reread '+p.name)
def line(o):return (json.dumps(o,sort_keys=True,separators=(',',':'))+'\n').encode('ascii')
def report(p,o):write(p,(json.dumps(o,sort_keys=True,indent=2)+'\n').encode('ascii'))
def rational(h):return F(struct.unpack('>d',bytes.fromhex(h))[0])
def ieee(x):
    check(x==F(float(x)),'representable binary64')
    return struct.pack('<d',float(x)).hex()
def p2(k):return F(2)**k
def log(x):
    a=x.numerator.bit_length()-x.denominator.bit_length()
    return a-int(x<p2(a))
def rn(x,digits,up=False):
    if not x:return F(0)
    check(x>0 or not up,'up mode expects magnitude')
    u=p2(max(-1022 if digits==53 else -126,log(abs(x)))+1-digits)
    return (ceil(abs(x)/u) if up else round(abs(x)/u))*u*(-1 if x<0 else 1)
def up(x):return rn(x,53,True)
def nearest(x):return rn(x,53)
def known(old,model):
    z=old/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip'
    check(digest(z.read_bytes())=='bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279','rc1')
    with zipfile.ZipFile(z) as zz:b=zz.read(z.stem+'/frozen/reference.jsonl')
    check(digest(b)=='6cf8dd7c20de2cdd284c026786bad28fa4aeb5109e71368c1c89fb8405697976','frozen reference')
    refs=list(map(json.loads,b.splitlines()))
    def inp(k,h):return read(model/k,h)
    frames=list(map(json.loads,inp('model-frames.jsonl','ec4af3f67ab02519a2344343631033977dadd1f21b886a12e3c76aa222245d5d').splitlines()))
    public=json.loads(inp('mass-summary.json','54becee77f6de4e248d3d63c1101de603e354dd3b808f4cadbfde17789d6d0bf'))['projection_hex']
    scaled=json.loads(inp('scaled-weights.json','f0a0248f438a9485f938b2631f13c6e3f76f7a30201ad65ec8dc19005848317d'))['classes']
    fam=list(map(json.loads,inp('order-families.jsonl','cfb28541ba03e06c7fb4ecab707212fe6b931823e79409424308aa8f6b44a5bc').splitlines()))
    check(len(frames)==len(refs)==618 and len(public)==len(scaled)==39 and len(fam)==190,'input extents')
    return refs,frames,public,scaled,fam
def endpoints(pair):return tuple(map(F,pair[:2]))
def layout(ref):
    s=ref['parameters'];flip=-1 if s['signed'] else 1
    if s['family']=='max':
        m=s['m'];return 'max'+str(m),m,F(flip),F(flip*s['v']),'max','far'
    return s['gap'],131,F(0),flip*F(s['amplitude']),'other','tail'

def profile(refs,frames,public,scaled):
    clusters={}
    for i,(ref,f) in enumerate(zip(refs,frames)):
        name,m,_,_,winner,tail=layout(ref)
        check(f['index']==i and f['axis']==ref['active_coordinate'],'fixture')
        if winner=='max':check(ref['weights']['near']==ref['weights']['far'],'common far bracket')
        r=clusters.setdefault(name,dict(m=m,lor=F(0),hir=F(1),lot=F(0),hit=F(1),scale_l=F(0),scale_h=F(1),swl=F(0),swh=F(1),
                  wr=endpoints(ref['weights'][winner]),tr=endpoints(ref['weights'][tail]),n=0))
        check(r['wr']==endpoints(ref['weights'][winner]) and r['tr']==endpoints(ref['weights'][tail]),'common truth')
        r['n']+=1
        for lab in ['sequential','grouped']:
            entries=f[lab]['weight_keys']
            check(entries[0][:2]==['0',m] and sum(e[1] for e in entries)==132,'keys and order')
            for gap,n,k in entries:
                w=public[k];v=scaled[k]
                check(digest(line(v))==k and v['gap']==gap and v['maxima']==m,'wrong box')
                a,b=('lor','hir') if gap=='0' else ('lot','hit')
                r[a]=max(r[a],rational(w['lower']));r[b]=min(r[b],rational(w['upper']))
                a,b=('swl','swh') if gap=='0' else ('scale_l','scale_h')
                r[a]=max(r[a],rational(v['lower_hex'])*p2(v['scale_pow2']))
                r[b]=min(r[b],rational(v['upper_hex'])*p2(v['scale_pow2']))
        check(r['lor']<=r['wr'][0]<=r['wr'][1]<=r['hir'] and r['lot']<=r['tr'][0]<=r['tr'][1]<=r['hit'],'public interval')
    check(len(clusters)==5,'families')
    return clusters
def choose(r,k,strong=False):
    """Intersect with tied winner and tail constraints. At m=1 or 2 all tails
    may share the same positive center. At m=131 there is exactly one tail."""
    m=r['m'];n=132-m;Q=1<<k
    w1,w2=r['lor'],r['hir'];t1,t2=r['lot'],r['hit']
    if strong and m==131:
        t1,t2=max(t1,r['scale_l']),min(t2,r['scale_h'])
        w1,w2=max(w1,r['swl']),min(w2,r['swh'])
    left=max(1,ceil(t1*Q),ceil(F(Q-m*floor(w2*Q),n)))
    right=min(floor(t2*Q),floor(F(Q-m*ceil(w1*Q),n)))
    # m=1 or 2 divides Q and n on the positive ranges used here.
    step=1 if m in (1,2) else m
    if step==1:check(Q%m==n%m==0,'even count')
    else:check(n==1,'one tail')
    first=left+((Q-left)%step);last=right-((right-Q)%step)
    info=dict(k=k,first=str(first),left=str(left),right=str(right),step=step,available=first<=right)
    if first>right:return None,info
    t=(sum(r['tr'])/2)*Q
    y=min(last,max(first,first+step*round((t-first)/step)))
    x=(Q-n*y)//m
    check(m*x+n*y==Q and y>0 and x>0,'mass')
    check(w1<=F(x,Q)<=w2 and t1<=F(y,Q)<=t2,'inside original intersections')
    return (x,y),info
def field(x,rng,Q):
    lo,hi=rng
    a,b=min(x,floor(lo*Q)),max(x,ceil(hi*Q))
    rad=max(x-a,b-x)
    check(0<=a<=x<=b<=Q and F(a,Q)<=lo<=hi<=F(b,Q) and x-rad<=a<=b<=x+rad,'field')
    return list(map(str,(x,a,b,rad)))
def shape(r,k,strong):
    pair,meta=choose(r,k,strong);check(pair is not None,'grid')
    a,b=pair;Q=1<<k
    return dict(m=r['m'],winner=field(a,r['wr'],Q),tail=field(b,r['tr'],Q),
          scaled_compatible=(r['swl']<=F(a,Q)<=r['swh'] and r['scale_l']<=F(b,Q)<=r['scale_h']))
def scales(profiles):
    limits={}
    for name,r in profiles.items():
        limits[name]={}
        for strong in [False,True]:
            k=1074
            while choose(r,k,strong)[0] is None:
                k+=1;check(k<=1152,'unexpected precision')
            current,meta=choose(r,k,strong);pr,proof=choose(r,k-1,strong)
            check(pr is None and current is not None,'minimality')
            limits[name]['also_scaled_131' if strong else 'public']={'minimum':k,'preceding':proof,'attained':meta}
    return limits
def certified(ref,s,k):
    name,m,a,v,winner,tail=layout(ref);Q=1<<k;n=132-m
    check(s['m']==m,'association')
    def vals(pos,real):
        w,l,h,r=[F(int(z),Q) for z in s[pos]];l0,h0=endpoints(ref['weights'][real])
        check(0<w<=1 and 0<=l<=w<=h<=1 and l<=l0<=h0<=h and w-r<=l and h<=w+r,'coverage and positive center')
        return w,r
    x,rx=vals('winner',winner);y,ry=vals('tail',tail)
    check(m*x+n*y==1,'unit mass')
    weighted=m*x*a+n*y*v
    check(weighted==a+n*y*(v-a),'complement')
    # The true mass and the surrogate mass are each exactly one. Remove a
    # from every V before evaluating the error, never from the nominal alone.
    bw=up(n*ry*abs(v-a));h=nearest(weighted)
    ar=up(abs(h-weighted));pre=up(bw+ar)
    lo,hi=endpoints(ref['target'])
    check(max(abs(weighted-lo),abs(weighted-hi))<=bw and max(abs(h-lo),abs(h-hi))<=pre,'true target')
    plans={}
    for fmt,p in [('FP64',53),('FP32',24),('BF16',8)]:
        z=rn(h,p);bo=up(abs(h-z));total=up(bo+pre)
        ok=(lo==hi==z==total==0) or (z!=0 and 11*total<=abs(z))
        accurate=all(10*abs(z-t)<=abs(t) for t in (lo,hi))
        check(accurate==ok,'threshold')
        if ok:check(abs(99*h-100*z)+99*pre<=10*abs(z),'box criterion')
        plans[fmt]=dict(deliver=ok,z=ieee(z) if ok else None,output=ieee(bo),total=ieee(total))
    return dict(profile=name,stored=ref['stored_sha256'],axis=ref['active_coordinate'],h=ieee(h),
          weight=ieee(bw),arith=ieee(ar),pre=ieee(pre),modes=plans)
def main(old,model,out):
    refs,frames,public,scaled,fam=known(old,model)
    profiles=profile(refs,frames,public,scaled);lim=scales(profiles)
    out.mkdir(mode=0o700)
    trials={};check(set(profiles)=={'max1','max2','712/1','90719/128','181439/256'},'expected')
    for strong,key in [(False,'public'),(True,'also_scaled_131')]:
        k=max(v[key]['minimum'] for v in lim.values())
        check(1024<k<2304,'frozen fixed point domain')
        patterns={s:shape(r,k,strong) for s,r in profiles.items()}
        cnt=Counter();pack=[];areas=defaultdict(Counter)
        for i,(ref,f) in enumerate(zip(refs,frames)):
            name,m,*_=layout(ref);sh=patterns[name]
            z=certified(ref,sh,k)
            pack.append(dict(index=i,**z))
            if sh['scaled_compatible']:cnt['same_scaled_boxes']+=1
            cnt['unit_and_positive']+=1
            for fmt,d in z['modes'].items():
                ok=d['deliver']
                for label in ['sequential','grouped']:
                    p=f[label]['modes'][fmt]
                    check(ok==p['would_pass'],'format feasibility')
                    if not ok:continue
                    prv=rational(p['counterfactual_z_hex'])
                    now=rational(bytes.fromhex(d['z'])[::-1].hex())
                    lo,hi=endpoints(ref['target'])
                    if now==prv:kind='same'
                    elif max(abs(now-lo),abs(now-hi))<max(F(0),prv-hi,lo-prv):kind='closer'
                    elif max(abs(prv-lo),abs(prv-hi))<max(F(0),now-hi,lo-now):kind='farther'
                    else:kind='unresolved'
                    areas[label][kind]+=2;areas[label][fmt+'_'+kind]+=2
                cnt[fmt+('_returned' if ok else '_withheld')]+=2
            cnt['zero_pre' if rational(bytes.fromhex(z['pre'])[::-1].hex())==0 else 'positive_pre']+=1
        for family in fam:
            ids=family['indices'];check(len({(pack[j]['axis'],pack[j]['h'],pack[j]['pre'],line(pack[j]['modes'])) for j in ids})==1,'family differs')
        check(sum(len(t['indices']) for t in fam)==618,'family sum')
        report(out/('profiles-'+str(k)+'.json'),dict(bits=k,encoding='uq2304.'+str(k),groups=patterns))
        write(out/('proposal-'+str(k)+'.jsonl'),b''.join(map(line,pack)))
        trials[key]=dict(k=k,counts=cnt,comparisons=dict(areas),families_with_identical_plans=len(fam))
    check([trials[t]['k'] for t in trials]==[1080,1083],'precision thresholds')
    report(out/'proposal.json',dict(minima=lim,trials=trials,scope='Synthetic normalized witness. Two settings per format. No native or candidate credit.'))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS propose.py OLD MODEL_DIR NEW_OUT')
    main(*map(Path,sys.argv[1:]))
