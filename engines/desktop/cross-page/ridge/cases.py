"""Bounded follow-up on strongly structured inputs. Separate controls and fresh draw."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,os,time,runpy,json,lzma
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HERE))
import pair,sparse as r
import sweep as t
from sweep import s,clock,atlas,qa,digest,reader,b,need,l,e
v=runpy.run_path(str(HERE/'verify.py'))
FILES=['ridge/'+n for n in ['cases.py','verify.py','sparse.py','PLAN.md','pair.py']]+[
      'band/lock.json','band/draw.json','ridge_challenge/generator.py','bank_boundary/lower.bin','bank_boundary/upper.bin']
def pins():return {k:digest((HOME/k).read_bytes())for k in sorted(FILES)}
def lock():
    t.seed();a=pins()
    need(a['ridge_challenge/generator.py']=='48dce12886fcf98bd7041555100ef1048ae30532f517a6f7b7f8fb3ba0224297','designer pin')
    s.jwrite(HERE/'lock.json',dict(utc=clock(),files=a));print(digest((HERE/'lock.json').read_bytes()))
def bound():
    t.seed()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'lock')
    return digest((HERE/'lock.json').read_bytes())
def draw():
    p=bound()
    need(not (HERE/'draw.json').exists(),'already drawn')
    s.jwrite(HERE/'draw.json',dict(utc=clock(),lock=p,hex=os.urandom(32).hex()))
    print(digest((HERE/'draw.json').read_bytes()))
def seed():
    p=bound();d=json.loads((HERE/'draw.json').read_bytes());key=bytes.fromhex(d['hex'])
    need(len(key)==32 and d['lock']==p,'seed')
    return key
def new(key):
    for name,fam,rows in pair.generate():yield 'pair',name,fam,rows
    f=s.get('ridge_challenge/generator.py','ridge_data')
    for name,fam,rows in f.generate(key):yield 'draw',name,fam,rows
def old(buf):
    out=[]
    for p,name,fam,rows,qs in t.panels(t.seed()):
        tree,meta=l.build(rows,buf)
        rt,x=r.extend(rows,buf,tree,meta)
        bare=v['plain'](tree)
        known=v['layout'](rows,bare,rt,x['switched'])
        z=Counter()
        for q in qs:
            prior=l.read(tree,buf,q);ev=r.read(rt,buf,q)
            if x['switched']:
                orig=b.read(bare,b.make(),q)
                v['verify'](rows,q,bare,rt,known,orig,prior,ev)
            else:
                if len(prior['trace'])==1:need(ev==prior,'ordinary')
                else:
                    need(prior['credits']+1==ev['credits'],'dispatch')
                    v['verify'](rows,q,bare,rt,None,dict(outcome='HOLD',trace=[prior['trace'][0]]),prior,ev)
            a0,a1=prior['outcome'],ev['outcome']
            z.update(calls=1,changed=int(a0!=a1),lost=int(a0=='YES'and a1!='YES'),
                     words=int(a0==a1=='YES'and prior['words']!=ev['words']),cost=ev['credits'],original=prior['credits'])
        out.append(dict(panel=p,name=name,raw=digest(reader.pack(rows)),band=digest(tree),ridge=digest(rt),
                        selected=x['switched'],extra_setup=x['extra'],**dict(z)))
    need(sum(x['calls']for x in out)==21787,'historical calls')
    return out
def run(dst):
    key=seed();dst.mkdir();buf=l.r.make();core=b.make();wt=qa['verify_rom'](core)
    names=set();cuts=set();builds=[];ledger=[];times=[];stat=defaultdict(Counter)
    pairs={};summaries={}
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as log,lzma.open(dst/'packets.bin.xz','xb',preset=2)as file:
        for p,name,fam,rows in new(key):
            need((p,name) not in names,'duplicate');names.add((p,name))
            raw=reader.pack(rows);rid=digest(raw)
            basic,mm=b.build(rows,core)
            deep,pm=l.r.build(rows,buf)
            ptag=e.addresses(rows,basic,deep,pm)
            start=time.process_time_ns()
            before,meta=l.build(rows,buf)
            elapsed=time.process_time_ns()-start;start=time.process_time_ns()
            tree,x=r.extend(rows,buf,before,meta)
            times.append(dict(panel=p,name=name,base=elapsed,extra=time.process_time_ns()-start))
            tags=t.layout(rows,basic,deep,before,pm,meta,ptag)
            switched=x['switched']
            known=v['layout'](rows,basic,tree,switched)
            tid=digest(tree);oid=digest(before)
            file.write(raw+before+tree)
            builds.append(dict(panel=p,name=name,family=fam,raw=rid,tree=tid,band=oid,kind=meta['kind'],eligible=meta['eligible'],
                        classes=meta['classes'],**{k:s.dump(u)if isinstance(u,dict)else u for k,u in x.items()}))
            if p=='pair':
                if name[-1]=='1':
                    need(oid=='0721c7dff83bcd9dff192023360ea16b33dedd0de463a40833ed916ea2548738','pair')
                    for ext,bytes_ in [('raw',raw),('band',before),('ridge',tree)]:
                        with (dst/(name+'.'+ext)).open('xb')as g:g.write(bytes_)
                pairs[name]=(before,tree)
            for i,q in enumerate(atlas['ALL'],1):
                prior=l.read(before,buf,q);ev=r.read(tree,buf,q)
                ov=b.read(basic,core,q);pv=l.r.read(deep,buf,q)
                qa['verify'](rows,q,wt,basic,ov)
                e.pricing(rows,q,deep,buf,pv,ov,ptag[q])
                t.check(rows,q,basic,before,tags[q],ov,pv,prior)
                delta=v['verify'](rows,q,basic,tree,known,ov,prior,ev)
                ref=s.oracle.reference(rows,q)
                oldvote,after=prior['outcome'],ev['outcome']
                need(ref.feasibility in ('POSSIBLE','IMPOSSIBLE'),'unknown')
                need(len(ev['visits'])<=4 and ev['attempts']<=2 and ev['credits']<=24576,'caps')
                need((after=='YES')==bool(ev['words']),'presence')
                if after=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','false impossibility')
                if after=='YES':need(ref.check(ev['words'])[0]=='PASS','false positive')
                test=(switched,len(known[1])if known else 0,int(bool(delta)),len(ev['visits']),ev['attempts'],after)
                if test not in cuts:
                    price=ev['credits']
                    need(r.read(tree,buf,q,price)==ev,'cap')
                    denied=r.read(tree,buf,q,price-1)
                    need(denied['outcome']=='HOLD' and not denied['words']and denied['denied']and denied['credits']<price,'cut')
                    cuts.add(test)
                hdr=dict(panel=p,name=name,family=fam,raw=rid,method='Ridge',tree=tid,a=q[0],b=q[1],index=i,delta=delta)
                data=s.dump(dict(**hdr,event=ev,original=prior)).encode()
                log.write(data+b'\n')
                upper=ref.check(ev['words'])[1]if after=='YES'else''
                ledger.append(dict(**hdr,verdict=after,actual=s.words(ev['words']),credits=ev['credits'],feasible=ref.feasibility,
                  nearest=s.words(ref.closest),reason=ev['reason'],upper=upper,visits=len(ev['visits']),rom=ev['rom_bytes'],
                  before=oldvote,old_actual=s.words(prior['words']),old_cost=prior['credits'],attempts=ev['attempts'],proof=digest(data)))
                u=stat[p]
                u.update({oldvote+'->'+after:1,ref.feasibility:1,'calls':1,'exceptions':int(ev['trace'][-1]['action']=='exceptions'),
                    'changed':int(after==oldvote=='YES'and prior['words']!=ev['words']),'lost':int(oldvote=='YES'and after!='YES'),
                    'nonnearest':int(after=='YES'and t.nonzero(ev['words'])!=t.nonzero(ref.closest)),
                    'feasible_holds':int(after=='HOLD'and ref.feasibility=='POSSIBLE'),'shifted':int(bool(delta)),
                    'old_cost':prior['credits'],'cost':ev['credits'],'records':len(ev['visits'])})
                u['max_cost']=max(u['max_cost'],ev['credits']);u['max_visits']=max(u['max_visits'],len(ev['visits']))
            print(p,name,meta['classes'],x['detail'].get('exceptions',0),u['exceptions'],len(ledger),flush=True)
    for k in '12345':
        a,c=pairs['lower'+k];d,f=pairs['upper'+k]
        summaries[k]=dict(equal_band=a==d,equal_ridge=c==f,different_band_bytes=sum(x!=y for x,y in zip(a,d,strict=True)),
                                            different_ridge_bytes=sum(x!=y for x,y in zip(c,f,strict=True)))
    need(summaries['1']['equal_band']and stat['pair']['calls']==5440 and stat['draw']['calls']>0,'scope')
    print('Comparing all previous streams',flush=True)
    historical=old(buf)
    for fn,data in [('builds',builds),('ledger',ledger),('host',times),('previous',historical)]:s.save(dst/(fn+'.csv'),data)
    record=dict(status='PASS',counts=stat,rows=len(ledger),streams=len(names),cut_tests=sorted(cuts),rom=digest(buf),
            historical={k:sum(i[k] for i in historical)for k in ('calls','selected','changed','lost','words','cost','original','extra_setup')},
            pairs=summaries,draw=digest((HERE/'draw.json').read_bytes()),freeze=bound())
    s.jwrite(dst/'summary.json',record);print(s.dump(record),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    cmd=sys.argv[1]
    if cmd=='freeze':lock()
    elif cmd=='draw':draw()
    elif cmd=='check':print(seed().hex())
    else:run(Path(cmd))
