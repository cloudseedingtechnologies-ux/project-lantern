"""Reconstruct positions, traffic, signed comparison and CPU observations. Never decides a result."""
from pathlib import Path
import csv,lzma,sys,json,hashlib,statistics as st
from collections import Counter,defaultdict
from itertools import groupby
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'orbit9'))
from assay import F1,F2,F3,sha,need,get,listing,write,snapshot,r,fmt,numeric,METHODS,dumps
from freeze import check
def save(path,rows):
    rows=list(rows)
    with path.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader()
        w.writerows(rows)
def integer(a,fields):
    for k in fields.split():a[k]=int(a[k])
    return a
def words(s):return tuple(int(x,16) for x in s.split())
def meters(row,m):
    selected=row['selected']if m=='Switch'else m
    checked=m!='Split'
    original=selected=='Split'
    new=not original
    return Counter(streams=1,orbit_series=int(new),fallback=int(checked and original),
                   screen=checked*row['screen'],preparation=checked*row['screen']+original*row['split_seal'],
                   raw_reads=20480*checked+original*row['split_raw'],early_public=original*row['split_public'],
                   payload=row['split_payload']if original else row['used'],supported=int(original or row['j']<=558))
SUMS=('streams orbit_series fallback screen preparation raw_reads early_public payload supported calls YES IMPOSSIBLE HOLD '
      'denied missed_yes wrong_nearest sign_only changed delivered_gain delivered_loss new_strict lost_strict '
      'online records late_public second zeros ties exact_cuts originals scores low_contact clear_est high_reads_est').split()
MAXES='peak peak_records peak_mult peak_bits'.split()
def pay(totals):
    res=Counter()
    for vals in totals:
        for k in SUMS:res[k]+=vals[k]
        for k in MAXES:res[k]=max(res[k],vals[k])
    p=7122*int(res['orbit_series']>0)
    fee=p+res['online']+res['preparation']
    reads=res['records']*512+res['late_public']
    res.update(cold=fee,init=p,per_stream_init=fee-p+7122*res['orbit_series'],query_bytes=reads,
               reads=reads+res['raw_reads']+res['early_public'],stress=fee+res['clear_est']+res['high_reads_est'])
    return dict(res)
def debit(t,call,baseline,m,row):
    y=call['outcome'];z=baseline['outcome']
    q=call['credits'];w=words(call['delivered']);k=words(call['nearest'])
    need(y in ('YES','IMPOSSIBLE','HOLD')and len(w)==(4 if y=='YES'else 0)and len(k)==4,'state')
    need((call['truth']==('POSSIBLE'if y=='YES'else 'IMPOSSIBLE'))or y=='HOLD','claim')
    need(call['nonnearest']==int(y=='YES'and numeric(w)!=numeric(k)) and
         call['zero_sign']==int(y=='YES'and numeric(w)==numeric(k)and w!=k),'word categories')
    need(q<=24576 and call['visits']<=15 and call['attempts']<=2,'price')
    cuts=json.loads(call['cuts'])
    if cuts:
        need(len(cuts)==2 and [x[0]for x in cuts]==[q-1,0] and all(0<=x[1]<=x[0] and x[2]for x in cuts),'denial')
    path=row['selected']if m=='Switch'else m
    projected=path not in ('Direct','Split')and row['j']<=558
    charge_clear=int(projected or(path=='Direct' and call['kind']=='zero'))*4097
    high=path not in ('Direct','Near','Split') and (call['depth']==532 or call['stopped']not in ('','capacity'))
    t['calls']+=1;t[y]+=1;t['online']+=q
    t['records']+=call['visits'];t['late_public']+=call['public']
    t['second']+=call['attempts']>1;t['missed_yes']+=call['truth']=='POSSIBLE'and y!='YES'
    t['denied']+=bool(call['stopped']);t['wrong_nearest']+=call['nonnearest'];t['sign_only']+=call['zero_sign']
    t['changed']+=y==z=='YES' and call['delivered']!=baseline['delivered']
    t['delivered_gain']+=y=='YES'and z!='YES';t['delivered_loss']+=y!='YES'and z=='YES'
    t['new_strict']+=y=='IMPOSSIBLE'and z!='IMPOSSIBLE';t['lost_strict']+=y!='IMPOSSIBLE'and z=='IMPOSSIBLE'
    t['zeros']+=call['zero']==15;t['ties']+=call['ties']!=0;t['exact_cuts']+=len(cuts)
    t['originals']+=row['j'];t['scores']+=call['scores'];t['low_contact']+=call['low_contact']
    t['peak']=max(t['peak'],q);t['peak_records']=max(t['peak_records'],call['visits'])
    t['peak_mult']=max(t['peak_mult'],int(call['mult']or 0));t['peak_bits']=max(t['peak_bits'],int(call['width']or 0))
    # Conservative stress runs. Charge 4097 scratch count initializations on every
    # projected call, and assume a full set of 132 extra 64-byte public splits on high reads.
    t['clear_est']+=charge_clear;t['high_reads_est']+=132*4*int(high)
def directory(src):
    pin=get(src/'receipt.json')
    need(listing(src)==pin['files'],'inventory '+src.name)
    with (src/'streams.csv').open()as f:
        a=csv.DictReader(f)
        need(a.fieldnames==F1,'fields')
        streams=[integer(row,'j used Pbound screen split_seal split_raw split_public split_payload queries')for row in a]
    need(len(streams)==pin['streams'],'length')
    with lzma.open(src/'wires.xz','rb')as w,lzma.open(src/'decisions.csv.xz','rt')as g:
        rr=csv.DictReader(g)
        need(rr.fieldnames==F2,'fields2')
        for row in streams:
            raw=w.read(20480)
            need(sha(raw)==row['raw'],'origin')
            s=r.prepare(raw)
            need((s.packet_sha,s.n,s.used,s.upper,s.plan,s.setup)==
                 (row['orbit_sha'],row['j'],row['used'],row['Pbound'],row['selected']=='Orbit',row['screen']),'seal')
            calls=[]
            for i in range(row['queries']):
                line={}
                for m in METHODS:
                    obj=integer(next(rr),'ordinal a b designated scores zero ties nonnearest zero_sign credits visits public attempts depth low_contact')
                    need(obj['id']==row['id'] and obj['method']==m and obj['ordinal']==i+1,'ledger key')
                    if line:need(all(obj[k]==line['Direct'][k] for k in F2[:10]),'call')
                    want=row['selected_sha']if m=='Switch'else row['split_sha']if m=='Split'else row['orbit_sha']if s.supported else '-'
                    need(obj['packet']==want,'packet')
                    need(len(obj['evidence'])==64,'evidence')
                    line[m]=obj
                need(line['Switch']['evidence']==line[row['selected']]['evidence'],'branch evidence')
                calls.append(line)
            need(len({(x['Direct']['a'],x['Direct']['b'])for x in calls})==row['queries'],'duplicate')
            yield row,calls
        need(not w.read()and next(rr,None)is None,'exhaustion')
def multi(keep,h,bank):
    for m in METHODS:
        tx=[bank[i][m][h if h!=-1 else -1]for i in keep]
        yield dict(method=m,**pay(tx))
def per_scope(scope,keep,h,bank):
    z=list(multi(keep,h,bank))
    for item in z:
        def full(i,m):
            x=bank[i][m][h if h!=-1 else -1]
            return x['online']+x['preparation']+7122*int(x['orbit_series']>0)
        moves=[full(i,'Split')-full(i,item['method'])for i in keep]
        yield dict(scope=scope,H=h,**item,win=sum(x>0 for x in moves),same=moves.count(0),loss=sum(x<0 for x in moves))
def timing(source):
    d=get(source)
    need(d['seed']==check()and len(d['cpus'])==1,'timing')
    depth=d['rounds']
    need(depth>=7,'rounds')
    log={}
    for name,m,i,t,vals,wall in d['logs']:
        k=name,m,i
        need(k not in log and 0<=i<depth and m in METHODS and len(vals)==len(wall)==33 and vals==sorted(vals)and wall==sorted(wall),'observations')
        log[k]=vals,wall
    ids=sorted({k[0]for k in log})
    need(len(ids)==32 and len(log)==len(METHODS)*depth*32,'timing coverage')
    for h in range(33):
        for m in METHODS:
            ys=[[sum(log[name,m,i][j][h]for name in ids) for i in range(depth)]for j in range(2)]
            y,w=ys
            init=d['split_init'] if m=='Split' else d['orbit_init']
            yield dict(method=m,H=h,rounds=depth,init_ns=init,median_ns=st.median(y),min_ns=min(y),max_ns=max(y),
                       wall_ns=st.median(w),process_observations=json.dumps(y,separators=(',',':')))
def summary(records,dirs,out,times=None):
    out.mkdir()
    ids=set();heads={};bank={};families=defaultdict(list);groups=defaultdict(list)
    copies=defaultdict(list)
    moves=[];spans=[];long=[]
    count=Counter()
    for name in dirs:
        for row,calls in directory(records/name):
            i=row['id']
            need(row['raw']not in ids and i not in heads,'cross-stream duplicate')
            ids.add(row['raw']);heads[i]=row
            group=row['group']
            groups[group].append(i)
            if group.startswith('prior-'):groups['past'].append(i)
            if group=='fresh':families[row['family']].append(i)
            copies[row['split_sha']].append(i)
            prior=group.startswith('prior-')
            bank[i]={m:[meters(row,m)]for m in METHODS}
            for line in calls:
                b=line['Split'];s=line['Switch']
                count[group]+=1
                if group.startswith('prior-'):count['past']+=1
                for m in METHODS:
                    value=bank[i][m][-1].copy()
                    debit(value,line[m],b,m,row)
                    if prior:bank[i][m][-1]=value
                    else:bank[i][m].append(value)
                if (b['outcome'],b['delivered'])!=(s['outcome'],s['delivered']) or s['nonnearest']or s['zero_sign']:
                    moves.append(dict(group=group,id=i,name=row['name'],raw=row['raw'],ordinal=s['ordinal'],a=s['a'],b=s['b'],
                                      truth=s['truth'],nearest=s['nearest'],baseline=b['outcome'],old=b['delivered'],
                                      selected=s['kind'],outcome=s['outcome'],actual=s['delivered'],numeric=s['nonnearest'],sign=s['zero_sign']))
                if group in ('fresh','extension')and (s['attempts']==2 or line['Near']['outcome']=='HOLD'or line['Orbit']['outcome']=='HOLD'):
                    long.append(dict(group=group,id=i,name=row['name'],a=s['a'],b=s['b'],truth=s['truth'],nearest=s['nearest'],
                                     near=line['Near']['outcome'],low=line['Near']['delivered'],orbit=line['Orbit']['outcome'],
                                     reason=line['Orbit']['stopped'],contact=s['low_contact'],attempts=s['attempts'],
                                     selected=s['kind'],outcome=s['outcome'],actual=s['delivered'],cost=s['credits']))
            for n in ('Orbit','Switch','Split','Near','Direct','Relay','Far'):
                spans.append(dict(group=group,id=i,name=row['name'],family=row['family'],j=row['j'],route=row['selected'],method=n,**pay([bank[i][n][-1]])))
    need(count.get('fresh',1024)==1024 and count.get('past',61499)==61499 and count.get('extension',128)==128,'counts')
    scopes=[]
    for group,idx in sorted(groups.items()):scopes.extend(per_scope(group,idx,-1,bank))
    if 'past'in groups:
        for cond in ('sparse','dense','full544','full544sparse','full544dense'):
            sub=[x for x in groups['past']if ((not cond.startswith('full544') or heads[x]['queries']==544)
                 and ('sparse'not in cond or heads[x]['selected']=='Orbit')
                 and ('dense'not in cond or heads[x]['selected']=='Split'))]
            if sub:scopes.extend(per_scope(cond,sub,-1,bank))
    primary={s['scope']:{v['method']:v for v in scopes if v['scope']==s['scope']}for s in scopes}
    prefixes=[]
    if 'fresh'in groups:
        for h in range(33):
            prefixes.extend(per_scope('fresh',groups['fresh'],h,bank))
    if 'extension'in groups:
        for h in range(33):
            prefixes.extend(per_scope('extension',groups['extension'],h,bank))
    def output(name,data):
        if data:save(out/(name+'.csv'),data)
    output('outcomes',scopes)
    output('streams',spans)
    output('changes',moves)
    output('second',long)
    output('prefix',prefixes)
    output('families',[r for fam,xs in sorted(families.items())for r in per_scope(fam,xs,-1,bank)])
    if times:output('timing',list(timing(times)))
    overview={k:{m:v for m,v in data.items()if m in ('Split','Switch','Orbit')or k=='fresh'}for k,data in primary.items()if k in ('fresh','past','extension','full544','sparse','dense')}
    headline=dict(streams=len(ids),signed_calls=dict(count),results=overview,changes=len(moves),unique_split=len(copies),aliases=sum(len(c)>1 for c in copies.values()))
    snapshot(out/'headline.json',headline)
    print(dumps(dict(streams=len(ids),calls=count,files=listing(out))))
if __name__=='__main__':summary(Path(sys.argv[1]),sys.argv[4:],Path(sys.argv[2]),None if sys.argv[3]=='-'else Path(sys.argv[3]))
