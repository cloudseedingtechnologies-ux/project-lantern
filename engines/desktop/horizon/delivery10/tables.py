"""Auditable joins and invoices. All completed calls stay in their original panels."""
from pathlib import Path
from collections import defaultdict,Counter
from contextlib import ExitStack
import csv,json,lzma,hashlib,sys
PRICE={'S':91033,'O':7122,'L':15963,'P':25117,'B':39159,'R':33251}
ORDER='pa0 pa1 pa2 orbit ext controls main angles reserve radial fog arcs sky'.split()
PAIR=(('Split','Horizon'),('Mirror','Horizon'),('Checked','Horizon'),('Switch','Horizon'),
 ('Reach','Horizon'),('Frozen','Horizon'),('Horizon','Meridian'),('Meridian','ArcPolicy'),('Horizon','ArcPolicy'),
 ('ArcPolicy','Beam'),('ArcPolicy','Shore'),('ArcPolicy','Ripple'),('Beam','Shore'),('Shore','Ripple'),
 ('Horner','ArcPolicy'),('Horner','Shore'),('Wide','Shore'),('Split','Shore'),('Mirror','Shore'),
 ('Switch','Shore'),('Horizon','Shore'),('Checked','Shore'),('Shore','Seam'),('Ripple','Seam64'),
 ('ArcPolicy','Seam'),('Seam','Seam64'),('Mirror','Seam'),('Horner','Seam'),('Split','Seam'))
POLICY='Frozen Horizon Meridian ArcPolicy Beam Shore Ripple Seam Seam64'.split()
def need(b,m):
    if not b:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def data(k):
    return ['f'+k,'s'+(k[-1]if k.startswith('pa')else k),
        'marc'if k=='controls'else 'mt'+k+('b'if k in ('radial','reserve')else''),
        'z'+k,'b'+k,'q'+k,'rv'+k,'y'+k]
def inventory(d):
    z=json.loads((d/'receipt.json').read_bytes())
    files=z['files'] if 'files'in z else {'compare.jsonl.xz':z['sha']}
    need(files=={p.name:sha(p)for p in d.iterdir()if p.name!='receipt.json'},str(d))
    return z
def write_csv(out,rows):
    with out.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def numeric(w):
    return w.replace('8000','0000')
def masks(w,k):
    if not w:return 0
    return sum(1<<j for j,(a,b)in enumerate(zip(w.split(),k.split(),strict=True))if a!=b)
def failed(o,s):
    dec,word,v,b,risk=o
    mis=masks(word,s)
    return dict(y=dec,w=word,v=v or 0,b=b or 0,mismatch=mis,risk=risk,
        miss=int(bool(mis)and numeric(word)!=numeric(s)),sign=int(bool(mis)and numeric(word)==numeric(s)),
        cert=int(dec=='YES'and risk==0))
def flags(y):
    return (y['y']=='YES',y['y']=='IMPOSSIBLE',bool(y['cert']),
       y['y']=='YES'and not y['mismatch'],y['y']=='HOLD',y['y']=='ERROR')
def combine(cost,z):
    c={}
    for k in ('setup','setup_bytes','query','query_bytes','init','group_calls','attempted','possible','impossible',
              'delivered','strict','hold','error','cert','uncertified','matches','matching_uncertified','numerical','zero_sign',
              'fixes','sparse_charges','capacity'):
        c[k]=sum(x[k]for x in z)
    c['peak']=max(x['peak'] for x in z)
    banks={x['bank']for x in z if x['bank']}
    cold=c['query']+c['setup']+c['init']
    c.update(streams=len(z),total_reads=c['setup_bytes']+c['query_bytes'],
        writes=len(z)*15872-sum(int(not x['bank'])*15872 for x in z),
        banks=''.join(sorted(banks)))
    for field,val in [('cold',cold),('free_init',cold-c['init']),('once',cold-c['init']+sum(PRICE[i]for i in banks)),
            ('clear4097',cold+c['group_calls']*4097)]:
        c[field]=val if not c['error']else ''
    return dict(cost,**c)
def panels(base,sub,save,errors,changes,heads,tape,pairs):
    ds=[base/i for i in data(sub)]
    fr,sr,mr,zr,br,qr,rr,yr=map(inventory,ds)
    f,s,m,z,b,q,r,y=ds
    pins=list(map(lambda p:sha(p/'receipt.json'),ds))
    need(mr['source']==zr['parent']==pins[0] and sr['bindings']==fr['files'],'upstream')
    need(all(t['sources']==[pins[0],pins[3]]for t in (br,qr,rr))and yr['sources']==[pins[i]for i in (0,3,5,6)],'parents')
    need(yr['mode']=='pruned'and [br['bank']['price'],qr['bank']['price'],rr['bank']['price']]==[39159,39159,33251],'model')
    group='history'if sub.startswith('pa')else sub
    bymethod=defaultdict(Counter)
    with ExitStack()as stack:
        def records(p,k):return map(json.loads,stack.enter_context(lzma.open(p/(k+'.jsonl.xz'),'rt')))
        def meta(p):return map(json.loads,(p/'streams.jsonl').read_text().splitlines())
        wire=stack.enter_context(lzma.open(f/'wires.xz'))
        src=records(f,'ledger');bad=records(s,'compare')
        rest=[records(d,'calls')for d in (m,z,b,q,r,y)]
        n=0
        for a,t,h,i,j,k,l in zip(*(meta(d)for d in (f,m,z,b,q,r,y)),strict=True):
            uid=a['id'];plan=a['planner'];H=plan['horizon'];X=hashlib.sha256(wire.read(20480)).hexdigest()
            need(all((p['id'],p['raw'])==(uid,X)for p in (a,t,h,i,j,k,l)),'physical identity')
            J,M=plan['sites'],plan['axis'];use=J<=1024 and H*J<=544*(M+100)
            need((plan['route']=='Ray')==use==(h['route']=='Arc12')==(t['route']=='Arc')==(i['route']=='Beam')
                 ==(j['route']=='Shore')==(k['route']=='Ripple'),'dispatch')
            need(plan['early']is False or not use,'prefix conflict')
            setups={};routes={}
            def add(key,row,bank,route):
                setups[key]=(row['setup']if'setup'in row else row['prepare'],row['reads'],bank)
                routes[key]=route
            for key,info in a['setup'].items():
                if key in ('Light','Plain','Mono') and not fr['strict']:continue
                how=key
                if key=='Horizon':how=plan['route']
                if key=='Reach':how='Ray'if J<=1024 else 'Checked'
                if key=='Switch':how='Orbit' if info['bank']=='O' else 'Split'
                if key=='Mirror':how='Split'
                add(key,info,info['bank']if info['available']else '',how)
            add('Frozen',a['setup']['Horizon'],setups['Horizon'][2],plan['route'])
            for label,row,bank in [('Meridian',t,'P'),('ArcPolicy',h,'P'),('Beam',i,'B'),
                    ('Shore',j,'B'),('Ripple',k,'R'),('Seam',l['Shore'],'B'),('Seam64',l['Ripple'],'R')]:
                add(label,row,bank if use else 'S',row['route'])
            add('Wide',h['wide'],'S','Wide');add('Horner',h['horner'],'S','Horner')
            total=defaultdict(Counter);wins=defaultdict(Counter);seen=set();reps=0
            for offset in range(1,H+1):
                e=next(src);t1,z1,b1,q1,r1,y1=[next(st)for st in rest]
                addr=e['q'];target=e['nearest'];truth=e['truth'];ok=truth=='POSSIBLE'
                need((e['id'],e['index'])==(uid,offset)and all((u['id'],u['i'],u['q'])==(uid,offset,addr)
                     for u in (t1,z1,b1,q1,r1,y1)),'actual keys')
                reps+=int(tuple(addr)in seen);seen.add(tuple(addr));n+=1
                basev=e['results'];old=basev['Checked']
                if a['compact']:
                    d=next(bad)
                    need((d['id'],d['i'],d['q'],d['route'])==(uid,offset,addr,plan['route']),'frozen join')
                    ref=basev['Ray']
                    need(d['corrected']==[ref[z0]for z0 in ('y','w','v','b','risk')],'corrected replay')
                    if d['frozen'][0]=='ERROR':
                        errors.append(dict(panel=group,id=uid,i=offset,a=addr[0],b=addr[1],selected=int(use),reference=truth,
                          bound=d['exception'][-1],cost=d['exception'][-2],original=d['frozen'][0],corrected=ref['y']))
                    if use:old=failed(d['frozen'],target)
                calls=dict(basev,Mirror=basev['Split'],Horizon=basev[plan['route']],Frozen=old,
                     Reach=basev[routes['Reach']],Meridian=t1['arc']if use else basev['Checked'],
                     Wide=z1['Wide'],Horner=z1['Horner'],ArcPolicy=z1[h['route']],Beam=b1[i['route']],
                     Shore=q1[j['route']],Ripple=r1[k['route']],Seam=y1['Shore'],Seam64=y1['Ripple'])
                need(set(calls)==set(setups),'methods')
                identity=(group,uid,offset,addr[0],addr[1],truth,target)
                ff={}
                for key,u in calls.items():
                    a0=total[key];d0=u['y'];w0=u['w'];c0=u['v'];delta=u['mismatch'];x0=d0=='YES'
                    mask=u['risk']
                    need(d0 in ('YES','IMPOSSIBLE','HOLD','ERROR') and (x0==bool(w0)) and 0<=c0<=24576,'answer')
                    need((d0 in ('HOLD','ERROR')or x0==ok) and (not x0 or len(w0.split())==4),'truth')
                    need(delta==masks(w0,target) and (mask is None or not (delta&~mask)),'mask')
                    need(u['miss']==int(bool(delta)and numeric(w0)!=numeric(target)) and u['sign']==int(bool(delta)and not u['miss']),'change')
                    need(u['cert']==int(x0 and mask==0),'proof')
                    a0['attempted']+=1;a0['possible']+=ok;a0['impossible']+=not ok
                    a0['delivered']+=x0;a0['strict']+=d0=='IMPOSSIBLE';a0['hold']+=d0=='HOLD';a0['error']+=d0=='ERROR'
                    a0['cert']+=u['cert'];a0['uncertified']+=x0 and not u['cert']
                    a0['matches']+=x0 and not delta;a0['matching_uncertified']+=x0 and not delta and not u['cert']
                    a0['numerical']+=u['miss'];a0['zero_sign']+=u['sign']
                    a0['query']+=c0;a0['query_bytes']+=u['b'];a0['peak']=max(c0,a0['peak'])
                    a0['fixes']+=len(u.get('fixes',()))+len(u.get('stripe',()))
                    a0['group_calls']+=int(setups[key][2]in ('B','P','R','L'))
                    a0['capacity']+=not bool(setups[key][2])
                    a0['sparse_charges']+=int(c0==0)
                    ff[key]=flags(u)
                    if key in POLICY and (delta or d0 in ('HOLD','ERROR')or x0 and not u['cert']):
                        tape.writerow((*identity,key,d0,w0,mask,delta,c0))
                for was,now in PAIR:
                    v=ff[was];u=ff[now]
                    totals=wins[was,now]
                    if u!=v:
                        for z0,before,after in zip(['accurate','strict','cert','nearest','hold','error'],v,u):
                            if before!=after:totals[z0+('_gain'if after else'_loss')]+=1
                    diff=v[0]and u[0]and calls[was]['w']!=calls[now]['w']
                    if diff:totals['word_change']+=1
                    if (was,now)in (('ArcPolicy','Shore'),('Shore','Seam'),('Ripple','Seam64'),('Shore','Ripple')) and (diff or v!=u):
                        changes.writerow((*identity,was,now,*[calls[key][field]for key in (was,now)for field in ('y','w','risk','v')]))
            heads.append(dict(panel=group,id=uid,family=a['family'],raw=X,length=H,sites=J,axis=M,early=int(plan['early']),
                 screen=plan['screen'],probe=plan['probe'],prefix_bytes=plan['probe_reads'],grouped=int(use),
                 duplicates=reps,declared_charge=H*J,threshold=544*(M+100)))
            cold={}
            for key,(fee,reads,image) in setups.items():
                p=total[key]
                p.update({'setup':fee,'setup_bytes':reads,'init':PRICE.get(image,0)})
                p['bank']=image
                row=combine(dict(panel=group,id=uid,method=key,route=routes[key],bank=image),[p])
                cold[key]=row['cold']
                need(row['delivered']+row['strict']+row['hold']+row['error']==H and
                     row['matches']+row['zero_sign']+row['numerical']==row['delivered']and
                     row['cert']<=row['matches'],'decomposition')
                save.append(row)
                for field in ['query','query_bytes','delivered','strict','hold','cert','numerical','zero_sign','setup','setup_bytes']:
                    bymethod[key][field]+=row[field]
            for was,now in PAIR:
                w=wins[was,now]
                bill=cold[now]-cold[was] if cold[was]!='' and cold[now]!='' else ''
                repairs={a1+'_'+tag1:w[a1+'_'+tag1]for a1 in ('accurate','strict','cert','nearest','hold','error')for tag1 in ('gain','loss')}
                pairs.append(dict(panel=group,id=uid,before=was,after=now,cold_delta=bill,
                                  word_changes=w['word_change'],**repairs))
        need(not wire.read()and n==fr['calls']and all(next(k1,None)is None for k1 in [bad,src]+rest),'trailing')
    for key,tallies in [*fr['counts'].items(),('Meridian',mr['counts']),('ArcPolicy',zr['counts']['Horizon12']),
             ('Wide',zr['counts']['Wide']),('Horner',zr['counts']['Horner']),('Beam',br['calls']),
             ('Shore',qr['calls']),('Ripple',rr['calls']),('Seam',yr['counts']['Shore']),('Seam64',yr['counts']['Ripple'])]:
        z0=bymethod[key]
        for x,y0 in [('query','v'),('query_bytes','b'),('delivered','YES'),('strict','IMPOSSIBLE'),('hold','HOLD'),
                   ('cert','cert'),('numerical','miss'),('zero_sign','sign')]:
            need(z0[x]==tallies.get(y0,0),(sub,key,x,z0[x],tallies.get(y0)))
        if key.startswith('Seam'):
            need((z0['setup'],z0['setup_bytes'])==(tallies['setup'],tallies['reads']),'new setup')
def main(base,out,*subs):
    names=list(subs or ORDER)
    out.mkdir(mode=0o700)
    save=[];errors=[];heads=[];pairs=[]
    ids=['panel','id','index','a','b','truth','nearest']
    with lzma.open(out/'unresolved.csv.xz','xt',preset=2,newline='')as t,lzma.open(out/'changes.csv.xz','xt',preset=2,newline='')as s:
        tape=csv.writer(t,lineterminator='\n');changes=csv.writer(s,lineterminator='\n')
        tape.writerow(ids+['method','decision','words','risk','difference','credits'])
        changes.writerow(ids+['before','after']+[k+'_'+c for k in ['before','after']for c in ['decision','words','risk','credits']])
        for p in names:
            panels(base,p,save,errors,changes,heads,tape,pairs)
            print(p,file=sys.stderr,flush=True)
    write_csv(out/'wires.csv',heads)
    if errors:write_csv(out/'reserve_failures.csv',errors)
    write_csv(out/'streams.csv',save)
    write_csv(out/'stream_changes.csv',pairs)
    a=defaultdict(list);b=defaultdict(list);c=defaultdict(list)
    hh={(r['panel'],r['id']):r for r in heads}
    need(len(hh)==len(heads),'repeated wire name')
    for v in save:
        n=v['method'];p=v['panel'];h=hh[p,v['id']]
        a[p,n].append(v)
        b[p,n,h['family']].append(v)
    for v in pairs:c[v['panel'],v['before'],v['after']].append(v)
    grid={k:combine(dict(panel=k[0],method=k[1]),v)for k,v in sorted(a.items())}
    details=[combine(dict(panel=p,method=m,family=f),v)for(p,m,f),v in sorted(b.items())]
    write_csv(out/'results.csv',list(grid.values()))
    write_csv(out/'families.csv',details)
    gains=[]
    for (p,l,r),v in sorted(c.items()):
        g=grid[p,l];h=grid[p,r]
        valid=[s['cold_delta']for s in v if s['cold_delta']!='']
        delta=sum(valid)if len(valid)==len(v)else''
        if delta!='':need(h['cold']-g['cold']==delta,'invoice')
        rec={f:sum(x[f]for x in v)for f in v[0]if f not in ('panel','id','before','after','cold_delta')}
        for src,term in [('accurate','delivered'),('nearest','matches'),('cert','cert'),('strict','strict'),('hold','hold'),('error','error')]:
            need(rec[src+'_gain']-rec[src+'_loss']==h[term]-g[term],'cross-foot')
        gains.append(dict(panel=p,before=l,after=r,cold_delta=delta,cheaper=sum(q<0 for q in valid),
           costlier=sum(q>0 for q in valid),same=valid.count(0),unpriced=len(v)-len(valid),**rec))
    write_csv(out/'gains.csv',gains)
    # Sensitivity to a different declared length for the main set. No reader
    # is selected here. Both branches were actually evaluated at every address.
    if 'main'in names:
        pref=[]
        lines=lambda d:map(json.loads,(base/d/'streams.jsonl').read_text().splitlines())
        with lzma.open(base/'fmain'/'ledger.jsonl.xz')as f,lzma.open(base/'zmain'/'calls.jsonl.xz')as z,lzma.open(base/'qmain'/'calls.jsonl.xz')as q:
            for one,two,three in zip(lines('fmain'),lines('zmain'),lines('qmain'),strict=True):
                plan=one['planner'];u=one['id']
                need(plan['horizon']==64 and plan['probe']==4,'prefix')
                s=Counter()
                for num in range(1,65):
                    g=json.loads(next(f));a0=json.loads(next(z));b0=json.loads(next(q))
                    need(u==g['id']==a0['id']==b0['id']and g['q']==a0['q']==b0['q'],'prefix id')
                    s['Mirror']+=g['results']['Split']['v'];s['Horner']+=a0['Horner']['v']
                    if 'Shore'in b0:s['Shore']+=b0['Shore']['v']
                    if num in (1,2,4,8,16,32,48,64):
                        selected=plan['sites']<=1024 and plan['sites']*num<=544*(plan['axis']+100)
                        compact=s['Shore']+two['grouped']['prepare']+PRICE['B'] if two['grouped']else ''
                        dense=s['Horner']+two['horner']['prepare']+PRICE['S']
                        mirror=s['Mirror']+one['setup']['Mirror']['prepare']+PRICE['S']
                        current=4+(compact if selected else dense+plan['screen'])
                        pref.append(dict(id=u,H=num,J=plan['sites'],M=plan['axis'],grouped=int(selected),
                               Shore=current,grouped_only=compact,Horner=dense,Mirror=mirror))
    if 'main'in names:write_csv(out/'prefix.csv',pref)
    allfiles={p.name:sha(p)for p in sorted(out.iterdir())}
    summary=dict(prices=PRICE,panels=names,files=allfiles,streams=len(heads),
                repeated_addresses=sum(t['duplicates']for t in heads),
                repeated_wires=len(heads)-len({t['raw']for t in heads}),diagnostic_errors=len(errors))
    v=json.dumps(summary,sort_keys=True,separators=(',',':'))
    (out/'receipt.json').write_text(v+'\n');print(v)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
