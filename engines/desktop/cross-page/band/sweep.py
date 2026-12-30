"""Final prospective use of unused bits. Exact ordinary vote preservation."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,os,json,lzma,time,runpy,copy
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HERE))
import layers as l
import experiment as e
from experiment import j,s,digest,need,r,b,atlas,qa,reader,clock
review=runpy.run_path(str(HOME/'band_review/audit.py'))
FILES=['band/PLAN.md','band/layers.py','band/sweep.py','plus/lock.json','plus/draw.json',
       'band_review/audit.py','band_challenge/generator.py']
def pins():return {k:digest((HOME/k).read_bytes())for k in sorted(FILES)}
def lock():
    e.seed();v=pins()
    need(v['band_challenge/generator.py']=='bacfa45ce8fcf148275bedf21d2f2f0887e255b7b1a7b942e52adbe5ed8ff92d','generator')
    s.jwrite(HERE/'lock.json',dict(utc=clock(),files=v))
    print(digest((HERE/'lock.json').read_bytes()))
def bound():
    e.seed()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'lock')
    return digest((HERE/'lock.json').read_bytes())
def draw():
    p=bound()
    need(not (HERE/'draw.json').exists(),'already drawn')
    s.jwrite(HERE/'draw.json',dict(utc=clock(),lock=p,hex=os.urandom(32).hex()))
    print(digest((HERE/'draw.json').read_bytes()))
def seed():
    p=bound();d=json.loads((HERE/'draw.json').read_bytes())
    key=bytes.fromhex(d['hex'])
    need(len(key)==32 and d['lock']==p,'draw')
    return key
def panels(key):
    for p,name,fam,rows,qs in e.panels(e.seed()):yield ('precision'if p=='fresh'else p),name,fam,rows,qs
    f=s.get('band_challenge/generator.py','band_data')
    for name,fam,rows in f.generate(key):yield 'last',name,fam,rows,atlas['ALL']
def addr(q):
    ix=qa['INDEX'][q]
    return ix//18*512+ix%18*28
def layout(rows,base,deep,tree,prev,info,tag):
    area=tree[15472:]+b''.join(tree[k+504:k+512]for k in range(0,15360,512))
    other=bytearray(tree)
    other[15472:]=bytes(400)
    for k in range(0,15360,512):other[k+504:k+512]=bytes(8)
    tags={};el=[]
    for q in atlas['ALL']:
        i=addr(q)
        tags[q]=other[i+26]>>1
        other[i+26]&=1
        sft=int.from_bytes(base[i+25:i+27],'little')
        m=base[i+27]
        if 183<=sft-(m>>4)<=190 and (m&15)!=15:el.append(q)
    need(other==base and len(el)==info['eligible'] and prev['classes']==info['classes'],'base or screen')
    labels=dict.fromkeys(tags,0);mode='ordinary';usable=bytes(640)
    if el and prev['classes']<=2:
        mode='deep';usable=deep[15472:]+bytes(240)
        for q,t in tag.items():labels[q]=t+96 if t else 0
    elif el:
        width=4 if len(el)<=32 else 2
        mode='suffix'+str(8*width)
        if len({t[0]for t in rows})<len({t[1]for t in rows}):el.sort(key=lambda q:qa['INDEX'][q[::-1]])
        msg=bytearray()
        for k,q in enumerate(el[:64]):
            labels[q]=k+(1 if width==4 else 33)
            values=review['_centers'](rows,q)
            i=addr(q)
            shifts=[310+(base[i+27]>>4)]+[int.from_bytes(base[i+25:i+27],'little')]*4
            for v,d in zip(values,shifts,strict=True):
                limb=v%(1<<d)//(1<<(d-width*8))
                msg.extend(limb.to_bytes(width,'little'))
        usable=bytes(msg).ljust(640,b'\0')
    need(tags==labels and area==usable and mode==info['kind'],'placement')
    need(info['covered']==sum(bool(t)for t in tags.values()) and info['occupied']<=640,'occupancy')
    return tags
def check(rows,q,base,tree,code,ov,pv,ev):
    need(ev['trace'][0]==ov['trace'][0] and not ev['opens'] and not ev['denied'],'initial proof')
    if ov['outcome']!='HOLD':
        need(ev==ov,'altered ordinary vote')
        return
    C=Counter(ov['units'])
    def cost():return sum(C[k]*v for k,v in qa['PRICE'].items())
    if code==0:
        c=copy.deepcopy(ov);c['credits']+=1;c['units']['Compare']+=1
        need(c==ev,'no extra')
        return
    need(len(ev['trace'])==ev['attempts']==2,'attempts')
    step=ev['trace'][1]
    if code>96:
        # Ordinary ROM address is reused. Two tag comparisons replace the two Plus tag tests.
        want=copy.deepcopy(pv);delta=ov['credits']-4
        want['credits']+=delta;want['attempts']=2
        want['trace'][0]['cost']+=delta
        if want['negative']is not None:want['negative']['cost']+=delta
        want['trace'].insert(0,ov['trace'][0])
        C.update(pv['units']);C['rom']-=1;want['units']=dict(C)
        need(ev==want,'deep cost or proof')
        return
    need(review['verify_extra'](rows,q,base,tree,ev),'suffix audit')
    mask=base[addr(q)+27]&15;n=4-mask.bit_count()
    words,ok,T=qa['G']['gate'](step['box'])
    C.update(T)
    C.update(Compare=3,Add=8+2*n,Sub=4+2*n,LShift=11+2*n,BitAnd=4)
    need(step['action']=='suffix' and step['cost']==cost() and ev['rom_bytes']==2,'suffix gate cost')
    reason='suffix'
    if not ok:
        reason='impossible'if qa['_exclude'](step['box'],words,mask,C)else'box'
        need(step['negative']==ev['negative'] and ev['negative']['cost']==cost() and ev['negative']['rule']=='relative_denominator_or_subnormal','exclusion cost')
    need(ev['reason']==reason and ev['units']==dict(C) and cost()==ev['credits'],'suffix receipt')
def nonzero(words):return tuple(0 if a==32768 else a for a in words)
def run(dst):
    key=seed();dst.mkdir();buf=r.make();old=b.make();wt=qa['verify_rom'](old)
    builds=[];ledger=[];times=[];cuts=set();stat=defaultdict(Counter);names=set()
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as log,lzma.open(dst/'packets.bin.xz','xb',preset=2)as packets:
        for p,name,fam,rows,queries in panels(key):
            need((p,name)not in names,'duplicates');names.add((p,name))
            raw=reader.pack(rows);rid=digest(raw);qs=tuple(queries)
            if p=='last':need(len(qs)==544 and set(qs)==set(atlas['ALL']),'coverage')
            base,mm=b.build(rows,old)
            deep,prev=r.build(rows,buf)
            dtags=e.addresses(rows,base,deep,prev)
            start=time.process_time_ns()
            tree,info=l.build(rows,buf)
            times.append(dict(panel=p,name=name,cpu=time.process_time_ns()-start))
            tags=layout(rows,base,deep,tree,prev,info,dtags)
            need(mm['credits']==info['base_estimate'],'price')
            packets.write(tree)
            tid=digest(tree);oid=digest(base);did=digest(deep)
            builds.append(dict(panel=p,name=name,family=fam,raw=rid,tree=tid,original_tree=oid,plus_tree=did,
                plus_estimate=prev['setup_estimate'],**{k:s.dump(v)if isinstance(v,dict)else v for k,v in info.items()}))
            for i,q in enumerate(qs,1):
                ov=b.read(base,old,q)
                need(qa['verify'](rows,q,wt,base,ov),'base audit')
                pv=r.read(deep,buf,q)
                e.pricing(rows,q,deep,buf,pv,ov,dtags[q])
                ev=l.read(tree,buf,q)
                code=tags[q]
                check(rows,q,base,tree,code,ov,pv,ev)
                ref=s.oracle.reference(rows,q)
                need(ref.feasibility in ('POSSIBLE','IMPOSSIBLE'),'oracle')
                oldvote,plus,now=ov['outcome'],pv['outcome'],ev['outcome']
                need(1<=len(ev['visits'])<=4 and ev['credits']<=24576,'limits')
                need((now=='YES')==bool(ev['words']) and ev['attempts']<=2,'presence')
                if now=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','false negative')
                if now=='YES':need(ref.check(ev['words'])[0]=='PASS','false positive')
                cut=(info['kind'],int(bool(code)),len(ev['visits']),oldvote,now)
                if cut not in cuts:
                    c=ev['credits']
                    need(l.read(tree,buf,q,c)==ev,'cap')
                    deny=l.read(tree,buf,q,c-1)
                    need(deny['outcome']=='HOLD' and not deny['words'] and deny['reason']=='budget' and deny['denied'] and deny['credits']<c,'denial')
                    if oldvote=='HOLD' and code:
                        stop=l.read(tree,buf,q,ov['credits'])
                        need(stop['outcome']=='HOLD' and not stop['words'] and stop['reason']=='budget','first cap')
                    cuts.add(cut)
                hdr=dict(panel=p,name=name,family=fam,raw=rid,method='Band',tree=tid,a=q[0],b=q[1],index=i,code=code)
                data=s.dump(dict(**hdr,event=ev)).encode()
                log.write(data+b'\n')
                upper=ref.check(ev['words'])[1]if now=='YES'else''
                ledger.append(dict(**hdr,verdict=now,actual=s.words(ev['words']),credits=ev['credits'],feasible=ref.feasibility,
                  nearest=s.words(ref.closest),reason=ev['reason'],upper=upper,visits=len(ev['visits']),rom=ev['rom_bytes'],
                  before=oldvote,old_actual=s.words(ov['words']),old_cost=ov['credits'],plus=plus,plus_actual=s.words(pv['words']),
                  plus_cost=pv['credits'],attempts=ev['attempts'],proof=digest(data)))
                u=stat[p]
                u.update({oldvote+'->'+now:1,'plus_'+plus+'->'+now:1,ref.feasibility:1,'calls':1,'extensions':ev['attempts']-1,
                  'changed':int(now==oldvote=='YES'and ov['words']!=ev['words']),'lost':int(oldvote=='YES'and now!='YES'),
                  'plus_changed':int(now==plus=='YES'and pv['words']!=ev['words']),'plus_lost':int(plus=='YES'and now!='YES'),
                  'nonnearest':int(now=='YES'and nonzero(ev['words'])!=nonzero(ref.closest)),
                  'nearest_word_mismatch':int(now=='YES'and ev['words']!=ref.closest),
                  'feasible_holds':int(now=='HOLD'and ref.feasibility=='POSSIBLE'),
                  'old_cost':ov['credits'],'cost':ev['credits'],'plus_cost':pv['credits'],'records':len(ev['visits'])})
                u['max_cost']=max(u['max_cost'],ev['credits'])
                u['max_visits']=max(u['max_visits'],len(ev['visits']))
            print(p,name,len(qs),info['kind'],info['eligible'],info['classes'],info['covered'],len(ledger),flush=True)
    need(sum(u['calls']for p,u in stat.items()if p!='last')==19611 and stat['last']['calls']>=544,'row count')
    for fn,data in [('builds',builds),('ledger',ledger),('host',times)]:s.save(dst/(fn+'.csv'),data)
    info=dict(status='PASS',counts=stat,rows=len(ledger),streams=len(names),cut_tests=sorted(cuts),rom=digest(buf),
          draw=digest((HERE/'draw.json').read_bytes()),freeze=bound())
    s.jwrite(dst/'summary.json',info)
    print(s.dump(info),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    cmd=sys.argv[1]
    if cmd=='freeze':lock()
    elif cmd=='draw':draw()
    elif cmd=='check':print(seed().hex())
    else:run(Path(cmd))
