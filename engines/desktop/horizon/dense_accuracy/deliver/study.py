"""Replay from verified record directories. No peeking at a query during Facet preparation."""
from pathlib import Path
import argparse,sys,hashlib,json,lzma
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parents[1]/'orbit_prior/deliver')]
import facet,facet_read,taylor
from facet import check,sha
def compact(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return sha(compact(x).encode())
def words(w):return ' '.join('%04x'%t for t in w)
def parse(s):return tuple(int(t,16)for t in s.split())
def numeric(w):return tuple(map(taylor.decode,w))
def unpack(raw):
    # Independent wire reader for the physical comparison.
    check(len(raw)==20480 and not any(raw[14336:]),'padding')
    rows=[]
    for i in range(2048):
        v=int.from_bytes(raw[7*i:7*i+7],'little')
        r=[]
        for _ in range(6):
            v,t=divmod(v,512);r.append(t-128)
        check(v==0 and max(r)<=128,'wire')
        rows.append(tuple(r))
    return tuple(rows)
def load(src):
    receipt=json.loads((src/'receipt.json').read_bytes())
    for k,pin in receipt['files'].items():check(sha((src/k).read_bytes())==pin,'parent file')
    with lzma.open(src/'ledger.jsonl.xz','rt')as events,lzma.open(src/'wires.xz','rb')as f:
        for m in map(json.loads,(src/'streams.jsonl').read_text().splitlines()):
            raw=f.read(20480)
            check(sha(raw)==m['raw'],'wire identity')
            yield raw,m,events
        check(not f.read() and not events.read(),'parent tail')
def testcaps(t,a,b,z):
    c=z['credits']
    check(1<=c<=24576 and not z['denied'],'budget')
    check(facet_read.ask(t,a,b,c)==z,'exact')
    for k in (c-1,0):
        u=facet_read.ask(t,a,b,k)
        check(u['denied'] and not u['words'] and u['decision']=='HOLD'and 0<=u['credits']<=k,'cut')
def panel(src,mode,emit):
    total=defaultdict(Counter);items=[];unique=set()
    h=hashlib.sha256()
    def publish(x):
        r=(compact(x)+'\n').encode()
        h.update(r)
        if emit:sys.stdout.buffer.write(r)
    for raw,m,ledger in load(src):
        t=facet.prepare(raw,mode)
        ref=taylor.Original(unpack(raw))
        k='dense' if m['planner']['route']=='Checked' else 'otherwise'
        before=m['setup']['Checked']
        c=Counter(streams=1,prepare=t.setup,baseline_setup=before['prepare'],setup_reads=t.reads,baseline_setup_reads=before['reads'])
        peak=Counter()
        check(len(t.packet)==15872 and len(t.rom)==69649 and sha(t.rom)==facet.hy.live.PUBLIC_SHA,'packet')
        for j in range(m['planner']['horizon']):
            x=json.loads(next(ledger))
            a,b=x['q']
            check(x['id']==m['id'] and x['index']==j+1 and (m['raw'],a,b)not in unique,'address')
            unique.add((m['raw'],a,b))
            new=facet_read.ask(t,a,b)
            testcaps(t,a,b,new)
            status=new['decision'];w=new['words']
            r=ref.check(a,b,w)
            near=tuple(r['nearest'])
            check((r['feasible'],words(near),r['zeros'],r['ties'])==(x['truth'],x['nearest'],x['zeros'],x['ties']),'physical')
            check(status=='HOLD' or (status=='YES')==(r['feasible']=='POSSIBLE'),'verdict')
            prev=x['results']['Checked']
            risk=new['uncertain']
            bad=sum(1<<i for i,(p,q)in enumerate(zip(w,near))if p!=q)
            check(bad&~risk==0,'false signed nearest')
            miss=int(bool(bad) and numeric(w)!=numeric(near))
            sign=int(bool(bad) and not miss)
            cert=int(status=='YES'and not risk)
            checked=(prev['y']=='YES')
            oldwords=parse(prev['w'])
            changed=int(checked and status=='YES' and w!=oldwords)
            if checked:
                check(r['feasible']=='POSSIBLE','old')
                check(taylor.probed(oldwords,r['box'],taylor.DIGITS)[1]<=0 or
                      (r['threshold_identity'] and numeric(near)==numeric(oldwords)),'old delivery')
            c.update(calls=1,yes=int(status=='YES'),no=int(status=='IMPOSSIBLE'),hold=int(status=='HOLD'),
               lost=int(checked and status!='YES'),gain=int(not checked and status=='YES'),
               proved=cert,miss=miss,sign=sign,flags=risk.bit_count(),changed=changed,
               proof_gained=int(cert and not prev['cert']),proof_lost=int(not cert and prev['cert']),
               nearest_gained=int(checked and status=='YES'and not bad and bool(prev['mismatch'])),
               nearest_lost=int(checked and status=='YES'and bool(bad) and not prev['mismatch']),
               credits=new['credits'],reads=512*new['visits']+new['public_reads'],
               base_yes=int(checked),base_proved=prev['cert'],base_miss=prev['miss'],base_sign=prev['sign'],
               base_credits=prev['v'],base_reads=prev['b'],base_flags=int(prev['risk'] or 0).bit_count())
            for name in ('width','mult','credits','visits'):peak[name]=max(peak[name],new[name])
            publish([m['id'],j+1,a,b,x['truth'],x['nearest'],x['zeros'],x['ties'],prev['y'],prev['w'],prev['risk'],
                prev['v'],status,words(w),risk,bad,new['credits'],new['visits'],new['route'],new['mask']])
        c['wins']=int(c['prepare']+c['credits'] < c['baseline_setup']+c['base_credits'])
        c['total']=c['prepare']+c['credits']+facet.hy.live.STARTUP
        c['baseline_total']=c['baseline_setup']+c['base_credits']+facet.hy.live.STARTUP
        for key in ('all',k):total[key].update(c)
        items.append(dict(id=m['id'],set=k,**facet.pin(t),details=t.details,peak=peak,cost=c))
    return dict(parent=sha((src/'receipt.json').read_bytes()),total=total,rows=h.hexdigest(),streams=items)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=('Facet','Simple'),default='Facet')
    p.add_argument('--rows',action='store_true')
    p.add_argument('sources',type=Path,nargs='+')
    arg=p.parse_args()
    allpanels=[panel(root,arg.mode,arg.rows)for root in arg.sources]
    top=defaultdict(Counter)
    for d in allpanels:
        for k,t in d['total'].items():top[k].update(t)
    payload=dict(mode=arg.mode,panels=allpanels,total=top)
    peak=Counter()
    for d in allpanels:
        for item in d['streams']:
            for k,t in item['peak'].items():peak[k]=max(peak[k],t)
    payload['peak']=peak
    print(json.dumps(payload,sort_keys=True,indent=2),file=(sys.stderr if arg.rows else sys.stdout))
if __name__=='__main__':main()
