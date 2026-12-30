"""Offline audit and per-request paired comparisons. Original algorithm files are read only."""
from pathlib import Path
import sys,struct,json,lzma,csv,hashlib
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent; N=H.parent
sys.path[:0]=[str(H),str(N/'trim_s_review'),str(N/'reserve_review')]
import reader as r
from reader import slim,trim,need,mirror,lens
import reserve_ref,slim_ref,grade,export
from grade import truth,physical,fmt,digest,recount,fee,line
LABELS=('Sequential','Guarded','Extra338','Reserve')
def check_box(b,ref,other):
    c,f,radius,mask=b
    dr=[0 if mask>>i&1 else radius for i in range(4)]
    need(ref.contains_y(tuple(x-y for x,y in zip(c,dr)),tuple(x+y for x,y in zip(c,dr)),1<<(f+133)),'physical envelope')
    for i,(ln,ld,hn,hd)in enumerate(other.box):
        need((c[i]-dr[i])*ld<=ln<<f and hn<<f<=(c[i]+dr[i])*hd,'second enclosure')
def check(z,boxes,nbase,tag,p,q,ref,other):
    seq=boxes[:nbase]
    start=slim_ref.guard(seq) if tag!='Sequential' else 0
    a=4-boxes[0][-1].bit_count()
    units,visits=recount.prep('Port32',p,q,boxes[0])
    if tag!='Sequential' and nbase>1:
        units.update(LShift=1,RShift=1,Sub=1,BitAnd=a,Compare=a)
        need(z.get('tie')==(start==0),'guard')
    need(visits==z['visits']==[1] and not z['table_bytes'] and not z['opens'] and not z['denied'],'traffic')
    for j,b in enumerate(boxes[start:]):
        index=start+j
        if index==nbase:
            units.update(LShift=a,Add=a+1)
            if tag=='Reserve':units.update(Mult=1,Sub=1)
        elif index:units.update(Add=1,Mult=1)
        t=z['trace'][j]
        need(b==(tuple(t['centers']),t['fraction'],t['radius'],t['mask']),'stage')
        other.normalized(t)
        words,vote,yes,no=recount.gate(b)
        need(slim_ref.vote(*b)==(tuple(words),vote),'independent gate')
        need(list(t['words'])==words and t['ok']==(vote=='YES'),'proposal')
        units+=yes
        need(t['cost']==fee(units),'positive charge')
        units+=no
        if no:need(t['negative']['cost']==fee(units) and t['negative']['impossible']==(vote=='IMPOSSIBLE'),'negative charge')
        if vote!='HOLD':break
    need(j+1==z['attempts']==len(z['trace']) and z['attempts']<=4 and vote==z['outcome'],'vote')
    need(Counter(z['units'])==units and z['credits']==fee(units)<=24576,'debit')
    need((list(z['words'])==words if vote=='YES'else not z['words']),'deliver')
    if vote=='YES':need(ref.check(z['words'])[0]=='PASS' and other.passes(z['words']),'actual error')
    if vote=='IMPOSSIBLE':need(not other.feasible and ref.feasibility=='IMPOSSIBLE','strict exclusion')
def machines():
    base=lens.make()
    pair=mirror.parity_rom(base);mirror.verify(base,pair)
    extended=r.table(pair)
    need(reserve_ref.parent_rom(extended,'Reserve')==pair,'parent ROM')
    return base,pair,extended
def compare(src,pre,out):
    out.mkdir(mode=0o700)
    base,pair,extended=machines()
    with (pre/'ledger.csv').open()as f:
        previous={(x['panel'],x['name'],int(x['q'])):x for x in csv.DictReader(f)}
    totals=defaultdict(Counter);rows=[];setup=[];trials=0
    with lzma.open(out/'packets.xz','xb',preset=2)as pk,lzma.open(out/'events.jsonl.xz','xb',preset=2)as ev:
        for panel,name,fam,m,raw,qs,reuse in export.read(src):
            g={}
            for key,*vals in struct.iter_unpack('<5h',raw):
                u=g.setdefault(key,[0]*5)
                for i,y in enumerate([1]+vals):u[i]+=y
            old=trim.build(raw,base)
            p=slim.build(raw,pair)
            need(p==slim.build(raw,base,False) and slim_ref.original(p)==old,'same parent')
            v=slim_ref.layout(raw,p,pair)
            need(v==slim_ref.layout(raw,p,base),'alternate ROM')
            packets={'Sequential':p,'Guarded':p};views={'Sequential':v,'Guarded':v}
            pk.write(p)
            for t,rom in zip(r.KINDS,(pair,extended),strict=True):
                tree=r.build(raw,rom,t)
                packets[t]=tree;pk.write(tree)
                views[t]=reserve_ref.layout(raw,tree,rom,t)
                need(reserve_ref.original(tree,t)==p,'recovered S')
                for q in v:need(views[t][q][:len(v[q])]==v[q],'prefix')
            ident={k:digest(value) for k,value in packets.items()}
            for t,z in packets.items():
                x=slim_fields(z)
                opts={q:b[-1][1] for q,b in views[t].items() if b[-1][1]>3}
                b=max(opts.values(),default=0)
                setup.append(dict(panel=panel,name=name,family=fam,raw=digest(raw),method=t,packet=ident[t],
                          occupied=len(g),span=max(g)-min(g),calls=len(qs),available=b,**x))
            for q in qs:
                trials+=1;u=previous.pop((panel,name,q))
                need(u['raw']==digest(raw)and u['trim']==digest(old),'binding')
                ref=truth.reference(raw,q);other=physical.Truth(g,q)
                need(ref.feasibility==u['feasible']==('POSSIBLE' if other.feasible else'IMPOSSIBLE')
                     and fmt(ref.closest)==u['nearest']==fmt(other.closest),'truth')
                for b in v[q]:check_box(b,ref,other)
                for t in r.KINDS:
                    for b in views[t][q][len(v[q]):]:check_box(b,ref,other)
                answers={}
                for tag in LABELS:
                    tree=packets[tag];rom=extended if tag=='Reserve'else pair
                    def run(cap):
                        if tag in r.KINDS:return r.read(tree,rom,q,tag,cap)
                        return slim.read(tree,rom,q,cap,guard=tag=='Guarded')
                    z=run(24576)
                    check(z,views[tag][q],len(v[q]),tag,p,q,ref,other)
                    charge=z['credits']
                    need(run(charge)==z,'inclusive')
                    for cap in (0,charge-1):
                        bad=run(cap)
                        need(bad['denied']and bad['credits']<=cap and not bad['words'] and bad['outcome']=='HOLD','cap')
                    result=z['outcome'];actual=fmt(z['words'])
                    answers[tag]=(result,actual)
                    if u['after']!='HOLD':need((result,actual)==(u['after'],u['words']),'previous words')
                    if tag=='Sequential'and u['after']!='HOLD':
                        need(charge==int(u['credits']),'unchanged tariff')
                    if tag=='Guarded':need(answers[tag]==answers['Sequential'],'schedule')
                    if tag in r.KINDS and answers['Guarded'][0]!='HOLD':need(z==saved,'tail changed a decision')
                    if tag=='Guarded':saved=z
                    if tag=='Reserve' and answers['Extra338'][0]!='HOLD'and result!=answers['Extra338'][0]:
                        totals[tag]['differences_to_extra']+=1
                    num=int(bool(z['words'])and list(map(physical.units,z['words']))!=list(map(physical.units,ref.closest)))
                    sign=int(bool(actual)and not num and actual!=u['nearest'])
                    row=dict(panel=panel,name=name,family=fam,raw=u['raw'],q=q,method=tag,tree=ident[tag],feasible=u['feasible'],
                             nearest=u['nearest'],port_result=u['before'],trim_result=u['after'],result=result,words=actual,
                             credits=charge,attempts=z['attempts'],visits=1,opens=0,wide=z['units']['wide'],
                             first=z['trace'][0]['fraction'],last=z['trace'][-1]['fraction'],available=views[tag][q][-1][1],
                             tie=z.get('tie'),nonnearest=num,zero_sign=sign)
                    rows.append(row);ev.write(line(dict(**row,event=z)))
                    s=totals[tag]
                    s.update(calls=1,credits=charge,attempts=z['attempts'],nonnearest=num,zero_sign=sign,baseline_held=int(u['after']=='HOLD'),
                             gain=int(u['after']=='HOLD'and result=='YES'),new_no=int(u['after']=='HOLD'and result=='IMPOSSIBLE'),
                             cap_denials=2,tail=int(z['trace'][-1]['fraction']>330))
                    s[result]+=1;s['peak']=max(s['peak'],charge)
    need(not previous and trials>0 and len(rows)==trials*4,'size')
    for name,table in [('ledger',rows),('builds',setup)]:
        with (out/(name+'.csv')).open('x',newline='')as f:
            w=csv.DictWriter(f,fieldnames=table[0]);w.writeheader();w.writerows(table)
    d=dict(status='PASS',methods=totals,queries=trials,files={p.name:digest(p.read_bytes())for p in out.iterdir()},
            paired=digest(pair),reserve=digest(extended))
    (out/'summary.json').write_bytes(line(d))
    print(trials,dict(totals['Reserve']))
def slim_fields(v):
    n=v[0]&63;w=v[1];m=v[2]&15;d=v[2]>>4
    a=4-m.bit_count();u=(32-n)*a
    if v[0]&128:
        y=(u+7)//8
        small=int.from_bytes(v[7:7+y],'little').bit_count()
        pos=7+2*y+(17*(u-small)+7)//8
    else:small=0;pos=7+((18*a+7)//8)*(32-n)
    start=pos+(n*a*(1+d)+sum(v[pos:pos+n*a])if d else n*a*w)
    extra=0
    if v[0]&64:
        # Extra338 has one mark byte, Reserve has the largest fit up to ten.
        extra=1
    return dict(sparse=int(bool(v[0]&128)),marks=n,width=w,active=a,short=small,growth=d,ordinary_end=pos,s_end=start,extended=extra)
if __name__=='__main__':compare(*map(Path,sys.argv[1:]))
