"""Synthetic direction addendum. Binds tests to the original rc1 and one new draw."""
from pathlib import Path
import sys,csv,os,hashlib,runpy,json,lzma,time,math
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import encode,decode,check,testcases
from encode import need,old,l,r,atlas
A=runpy.run_path(str(ROOT/'direction_audit/wedge.py'))
R=runpy.run_path(str(ROOT/'ridge/cases.py'))
t,s,e,qa,b,reader=map(R.get,('t','s','e','qa','b','reader'))
PRICE=qa['PRICE']
PRIOR='ad75767c859eb8a64d2a9b66ca409ebd64f8ce7882ba62c815b03c2978bbe601'
GEN='a8e7451c889afce8a3781a6792fa83725f33a7fb464758dc5d36a7b23a09ba52'
DESIGN='f91a2dd1f92fa254a5b907070e8c3eea994ba11b821af90361fb257adfba46fe'
BASIC=('Quartz','Plus','Band','Ridge')
# Template, option, address allocation
VARIANTS={'Direct':('Ridge',False,'Every'),'Envelope':('Ridge',True,'Every'),
 'Moments':('Ridge','moments','Every'),'Short':('Ridge','wedge','Short'),
 'NoExceptions':('Band','wedge','Every'),'Wedge':('Ridge','wedge','Every')}
METHODS=(*BASIC,*VARIANTS)
def sha(u):return hashlib.sha256(u).hexdigest()
def put(path,obj):
    with path.open('x')as f:
        json.dump(obj,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
def lines(h,obj):
    z=json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    h.write(z+b'\n')
    return sha(z)
def pins():
    R['seed']()
    selected=['direction/'+k for k in ('axis_gate.py','cache.py','check.py','decode.py','encode.py',
       'moment_gate.py','wedge_gate.py','sideways.py','tilt.py','wide.py','testcases.py','campaign.py','PROTOCOL.md')]
    selected+=[('direction_audit/'+k+'.py')for k in ['verify','orthogonal','moments','wedge']]
    selected+=['direction_math/check.py','direction_challenge/generator.py','direction_challenge/DESIGN.md',
          'ridge/lock.json','ridge/draw.json','ridge/shifted.py','band/draw.json']
    group={k:sha((ROOT/k).read_bytes())for k in selected}
    need(group['direction_challenge/generator.py']==GEN and group['direction_challenge/DESIGN.md']==DESIGN,'challenge change')
    return dict(files=group,primary='Wedge',methods=list(METHODS),parent=PRIOR)
def lock():
    put(HERE/'lock.json',dict(utc=t.clock(),frozen=pins()))
def bound():
    body=(HERE/'lock.json').read_bytes()
    need(json.loads(body)['frozen']==pins(),'source change')
    return sha(body)
def draw():
    h=bound();need(not (HERE/'draw.json').exists(),'already drawn')
    put(HERE/'draw.json',dict(utc=t.clock(),lock=h,hex=os.urandom(32).hex()))
def seed():
    d=json.loads((HERE/'draw.json').read_bytes())
    need(d['lock']==bound()and len(d['hex'])==64,'seed')
    return bytes.fromhex(d['hex'])
def inputs(which):
    Q=tuple(atlas['ALL'])
    if which=='history':
        for panel,name,family,rows,queries in t.panels(t.seed()):
            yield panel,name,family,rows,tuple(queries),()
        for panel,name,family,rows in R['new'](R['seed']()):
            yield panel,name,family,rows,Q,((1,0),)if panel=='pair'else()
    elif which in ('controls','pilot'):
        for name,family,rows,q in testcases.controls():
            yield family,name,family,rows,((q,) if which=='pilot'else Q),(q,)
    elif which=='fresh':
        key=seed()
        G=runpy.run_path(str(ROOT/'direction_challenge/generator.py'))
        for name,family,rows in G['generate'](key):
            yield 'fresh',name,family,tuple(rows),Q,tuple(G['targets'](name))
    else:raise ValueError('panel')
def unit(w):
    e=(w%32768)>>7
    x=(128+w%128)<<(e-1) if e else w%128
    return -x if w>>15 else x
def directed(ref):
    # Integer bounds on eta-0.1 at designated requests from a high precision
    # physical integral reader. No decimal or binary64 threshold comparisons.
    if ref._zero:return [0,0,1,'zero']
    bits=512;P=10**70
    D=ref._levels()
    for scale,(dl,dh,L,H)in D:
        if scale.bit_length()>=bits:break
    from math import isqrt
    def sq(a,b):return (0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b))
    a=b=c=d=0
    for w,lower,upper in zip(ref.closest,L,H,strict=True):
        u=unit(w)
        left=lower<<126;right=upper<<126
        x,y=sq(left,right);a+=x;b+=y
        x,y=sq(left-max(u*dl,u*dh),right-min(u*dl,u*dh))
        c+=x;d+=y
    if not a:return ['unknown','','','low precision']
    lo=isqrt(c*P*P//b)-P//10
    hi=isqrt(d*P*P//a)+1-P//10
    need(not (lo>0 and ref.feasibility=='POSSIBLE')and not(hi<0 and ref.feasibility=='IMPOSSIBLE'),'contradictory sign')
    return [lo,hi,P,scale.bit_length()-1]
def clean(method,ref,v):
    yes=v['outcome']=='YES'
    need(v['outcome']in ('YES','HOLD','IMPOSSIBLE')and bool(v['words'])==yes,'status')
    if yes:need(ref.check(v['words'])[0]=='PASS','invalid delivery '+method)
    if v['outcome']=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','invalid exclusion '+method)
    need(not v['denied']and 0<v['credits']==sum(v['units'][k]*p for k,p in PRICE.items())<=24576,'numerical limit')
    need(not v['opens']and 0<len(set(v['visits']))==len(v['visits'])<=15,'visits')
    need(len(v['trace'])==v['attempts']<=10,'tries')
def prepare(rows,core,buf):
    z,zz=b.build(rows,core)
    plus,p0=r.build(rows,buf)
    pt=e.addresses(rows,z,plus,p0)
    band,m=l.build(rows,buf)
    bt=t.layout(rows,z,plus,band,p0,m,pt)
    ridge,x=old.extend(rows,buf,band,m)
    rt=R['v']['layout'](rows,z,ridge,x['switched'])
    blobs=dict(zip(BASIC,(z,plus,band,ridge)))
    build={'Quartz':zz,'Plus':p0,'Band':m,'Ridge':x}
    charges=dict(Quartz=zz['credits'],Plus=p0['setup_estimate'],Band=m['estimate'],Ridge=x['estimate'])
    data={};reuse={}
    for name,(origin,orth,policy)in VARIANTS.items():
        packet,stats=encode.advance(rows,buf,blobs[origin],policy,True,orth)
        if name=='Wedge':
            plain,alt=encode.advance(rows,buf,blobs[origin],policy,False,orth)
            need(plain==packet,'cache affects encoding')
            stats['uncached']=alt
        # The independently restored bytes include every unused slot and tag.
        k=(blobs[origin],packet)
        if k not in reuse:reuse[k]=A['layout'](rows,*k)
        h=reuse[k]
        need(len(h)==stats['tally'].get('saved',0),'record count')
        data[name]=h;blobs[name]=packet;build[name]=stats
        charges[name]=charges[origin]+stats['extra_estimate']
    return blobs,build,charges,pt,bt,rt,data
def assess(rows,q,blobs,pt,bt,rt,data,core,buf,wt,cuts):
    z,plus,band,ridge=(blobs[k]for k in BASIC)
    o=b.read(z,core,q)
    need(qa['verify'](rows,q,wt,z,o),'original')
    p=r.read(plus,buf,q)
    e.pricing(rows,q,plus,buf,p,o,pt[q])
    v=l.read(band,buf,q)
    t.check(rows,q,z,band,bt[q],o,p,v)
    u=old.read(ridge,buf,q)
    R['v']['verify'](rows,q,z,ridge,rt,o,v,u)
    ref=s.oracle.reference(rows,q)
    need(ref.feasibility in ('POSSIBLE','IMPOSSIBLE'),'unresolved truth')
    vs=dict(zip(BASIC,(o,p,v,u)))
    if band==ridge:original=u
    else:
        original=old.read(band,buf,q)
        R['v']['verify'](rows,q,z,band,None,o,v,original)
    cache={}
    for name,(origin,orth,policy)in VARIANTS.items():
        base=original if origin=='Band'else u
        wire=blobs[name]
        if wire not in cache:
            cache[wire]=decode.read(wire,buf,q)
        vote=cache[wire]
        check.verify(rows,q,data[name],base,vote,A)
        vs[name]=vote
        z0=data[name].get(q,{})
        sig=(z0.get('n',0),int('j'in z0),int('e'in z0),int('wedge'in z0),
             vote['trace'][-1]['action'],vote['outcome'],len(vote['visits']),vote['attempts'])
        if sig not in cuts:
            cost=vote['credits']
            need(decode.read(wire,buf,q,cost)==vote,'cap replay')
            for n in (0,cost-1):
                miss=decode.read(wire,buf,q,n)
                need(miss['denied'] and miss['outcome']=='HOLD'and not miss['words']and miss['credits']<=n,'denial')
            cuts.add(sig)
    for method,w in vs.items():clean(method,ref,w)
    return ref,vs

def main(which,out):
    os.umask(0o077)
    if which!='pilot':seed()
    core=b.make();buf=r.make();wt=qa['verify_rom'](core)
    out.mkdir(mode=0o700)
    counts=defaultdict(lambda:defaultdict(Counter))
    names=set();cuts=set();raws=set();nq=0
    with (out/'ledger.csv').open('x',newline='')as f,(out/'builds.jsonl').open('xb')as g, \
         lzma.open(out/'events.jsonl.xz','xb',preset=2)as events,lzma.open(out/'packets.bin.xz','xb',preset=2)as packets:
        writer=None
        for panel,name,family,rows,queries,targets in inputs(which):
            identity=panel,name
            need(identity not in names and len(queries)==len(set(queries))and set(queries)<=set(atlas['ALL']),'id')
            need(len(set(targets))==len(targets)and set(targets)<=set(queries),'target')
            names.add(identity)
            raw=reader.pack(rows)
            need(len(raw)==20480,'raw')
            rawid=sha(raw);raws.add(rawid)
            blobs,build,charges,pt,bt,rt,data=prepare(rows,core,buf)
            trees={tag:sha(v)for tag,v in blobs.items()}
            hdr=dict(panel=panel,name=name,family=family,raw=rawid)
            seal=lines(g,dict(**hdr,trees=trees,build=build,charges=charges,queries=len(queries),targets=targets))
            packets.write(raw+b''.join(blobs[m]for m in METHODS))
            for i,q in enumerate(queries,1):
                ref,votes=assess(rows,q,blobs,pt,bt,rt,data,core,buf,wt,cuts)
                nq+=1
                targeted=q in targets
                rec=dict(**hdr,index=i,a=q[0],b=q[1],target=int(targeted),seal=seal,feasible=ref.feasibility,
                         nearest=s.words(ref.closest))
                if targeted:
                    lo,hi,den,bits=directed(ref)
                else:lo=hi=den=bits=''
                rec.update(eta_delta_lower=lo,eta_delta_upper=hi,den=den,bits=bits)
                # Compress equal event bodies only after checking each route.
                seq=[];lookup={};ids={}
                for method,event in votes.items():
                    z=s.dump(event)
                    if z not in lookup:
                        lookup[z]=len(seq);seq.append(event)
                    ids[method]=lookup[z]
                rec['event']=lines(events,dict(**rec,trees=trees,indices=ids,body=seq))
                for method,ev in votes.items():
                    action=ev['trace'][-1]['action']
                    meta=data.get(method,{}).get(q)
                    if meta is None:kind=''
                    else:kind='wedge'if 'wedge'in meta else'moments'if 'j'in meta else'orthogonal'if 'e'in meta else'unit'
                    for key,v in (('vote',ev['outcome']),('actual',s.words(ev['words'])),('cost',ev['credits']),
                      ('visits',len(ev['visits'])),('rom',ev['rom_bytes']),('tries',ev['attempts']),
                      ('action',action),('packed',kind),('suffix',8*meta['n']if meta else'')):
                        rec[method+'_'+key]=v
                    for pool in ([panel,panel+'-target'] if targeted else [panel]):
                        z=counts[pool][method];oldvote=votes['Ridge']['outcome'];now=ev['outcome']
                        z.update({now:1,'calls':1,'online':ev['credits'],'visits':len(ev['visits']),
                           'denied':int(bool(ev['denied'])),'attempts':ev['attempts'],
                           'held_possible':int(now=='HOLD'and ref.feasibility=='POSSIBLE'),
                           'gain':int(oldvote!='YES'and now=='YES'),'loss':int(oldvote=='YES'and now!='YES'),
                           'changed':int(oldvote==now=='YES'and votes['Ridge']['words']!=ev['words']),
                           'packed':int(meta is not None),'third':int(ev['attempts']==3),
                           'value_difference':int(now=='YES'and t.nonzero(ev['words'])!=t.nonzero(ref.closest)),
                           'word_difference':int(now=='YES'and ev['words']!=ref.closest)})
                        z['peak']=max(z['peak'],ev['credits'])
                        z['peak_slots']=max(z['peak_slots'],len(ev['visits']))
                    if method in VARIANTS:
                        p=votes[VARIANTS[method][0]]
                        if p['outcome']!='HOLD':
                            need(ev['outcome']==p['outcome'] and ev['words']==p['words'],'conclusive decision changed')
                if writer is None:
                    writer=csv.DictWriter(f,fieldnames=tuple(rec));writer.writeheader()
                writer.writerow(rec)
            print(panel,name,nq,build['Wedge']['tally'],flush=True)
    if which=='history':need(nq==21787+8704,'old coverage')
    if which=='controls':need(nq==25*544,'target coverage')
    if which=='fresh':need(len(names)==10 and nq==5440,'challenge size')
    if which!='pilot':seed()
    rec=dict(status='PASS',key=which,unique_inputs=len(raws),streams=len(names),queries=nq,
          methods=METHODS,controls=sorted(cuts),panels=counts,rom=sha(buf),core=sha(core),
          lock=bound()if which!='pilot'else None,draw=sha((HERE/'draw.json').read_bytes())if which!='pilot'else None,
          digests={p.name:sha(p.read_bytes())for p in out.iterdir()})
    put(out/'summary.json',rec)
    print('PASS',which,nq,len(names),len(cuts),'controls',flush=True)
if __name__=='__main__':
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and __debug__,'use -IBS')
    cmd=sys.argv[1]
    if cmd=='freeze':lock()
    elif cmd=='draw':draw()
    elif cmd=='check':print(bound(),seed().hex())
    else:main(cmd,Path(sys.argv[2]))
