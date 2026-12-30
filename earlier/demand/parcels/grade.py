"""Retrospective in-domain comparison with packet and call receipts."""
from pathlib import Path
from collections import Counter
import sys,os,csv,json,hashlib,lzma
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import parcel,charge
from parcel import branch,need
from inputs import read,dump,sha,get,listing
from charge import bill
def corpus(r,src):
    if src in ('new','old'):
        yield from read(r/src)
    elif src=='post':
        loc=r/'contacts'
        for k in get(loc/'contacts.json'):
            for j,arm in enumerate(k['rows']):
                name=k['name']+'_'+str(j)
                raw=(loc/(name+'.bin')).read_bytes()
                need(arm['raw']==sha(raw),'contact')
                yield dict(name=name,raw=arm['raw'],queries=[k['q']]),raw
    else:raise ValueError('input selector')
def saved(records,src):
    t={}
    for folder in (['scoreB']if src=='new'else['aB','bB']if src=='old'else[]):
        d=records/folder
        need(listing(d)==get(d/'receipt.json')['files'],'original pin')
        with (d/'ledger.csv').open()as f:
            for r in csv.DictReader(f):
                if r['method']!='Branch102':continue
                k=r['raw'],int(r['q'])
                need(k not in t,'duplicate')
                t[k]=r
    return t
def run(records,src,out):
    a=saved(records,src);out.mkdir()
    rows=[];t=Counter()
    with lzma.open(out/'packets.xz','xb',preset=2)as f:
        for s,raw in corpus(records,src):
            h=sha(raw)
            g=branch.relay._group(raw)
            n,y=parcel.three(raw)
            need(g==parcel.verify_three(raw,y) and n<=12243,'archive round trip')
            v,b=parcel.assemble(raw)
            client=parcel.Four(raw,v)
            old,base=bill.setup(raw,'Branch102')
            J=b['keys']
            e=base['credits']+sum(i<0 for i,x in branch._used(g))
            fixed,extra=charge.extra(v)
            need(0<=extra<=768,'surcharge')
            parsed,plans,bits=parcel.parse(v,parcel.primitive)
            occupied=branch._used(g)
            need(bits==b['bits']<=16183 and plans==list(branch._schedule(occupied)) and parsed==[(k+128,tuple(r))for k,r in occupied],'payload')
            need(b['prior_bytes']==base['length'] and b['calls']==base['ops'] and J==base['keys'],'geometry')
            need(v[0]==160+(bits+4095)//4096 and len(y)==1536 and len(v)==15872 and not any(v[2048:]),'prefix')
            t['streams']+=1;t['setup_four_extra_upper']+=fixed;t['setup_branch']+=e
            t['max_bits_three']=max(t['max_bits_three'],n)
            t['max_bits_four']=max(t['max_bits_four'],bits)
            sh3,sh4=sha(y),sha(v)
            f.write(y);f.write(v)
            for q in s['queries']:
                z=charge.charged(v,q)
                m=charge.charged(v,q,z['credits'])
                ans=client.ask(q)
                w=' '.join('%04x'%i for i in ans.words)
                a0=branch._box(old,q,'Branch102')
                need(z==m and z['box']==a0[:3] and z['stage']==a0[3] and
                     (z['outcome'],z['words'],z['route'])==(ans.outcome,ans.words,ans.route),'box and cap')
                if src=='post':
                    pre=bill.charged(old,q,'Branch102')
                    cost=pre['credits'];pg=pre['pages']
                    need((ans.outcome,ans.words)==(pre['outcome'],pre['words']),'post vote')
                else:
                    rec=a.pop((h,q));cost=int(rec['credits']);pg=int(rec['pages'])
                    need((rec['name'],rec['tree'],rec['result'],rec['words'],rec['route'])==(s['name'],sha(old),ans.outcome,w,ans.route),'receipt')
                need(z['denied']is None and z['credits']==cost+extra<=24473 and z['pages']<=4 and z['rom_bytes']<=83 and z['attempts']<=2,'cap')
                need(z['peak_result']<=1023 and z['peak_multiplier']<=511,'width')
                for cut in (0,z['credits']-1):
                    deny=charge.charged(v,q,cut)
                    need(deny['denied']is not None and deny['credits']<=cut and deny['outcome']=='HOLD'and not deny['words'],'withhold')
                    t['denials']+=1
                rows.append(dict(name=s['name'],raw=h,q=q,three=sh3,three_bits=n,four=sh4,four_bits=bits,keys=J,ops=b['calls'],
                   setup_branch=e,seal_extra_upper=fixed,old_pages=pg,pages=z['pages'],old_credits=cost,credits=z['credits'],
                   verdict=z['outcome'],words=w,stage=z['stage'],peak_bits=z['peak_result'],peak_multiplier=z['peak_multiplier']))
                t['calls']+=1;t[z['outcome']]+=1;t['old_pages']+=pg;t['pages']+=z['pages']
                t['old_credits']+=cost;t['credits']+=z['credits']
                t['peak']=max(t['peak'],z['credits'])
                t['page_win']+=pg>z['pages'];t['page_loss']+=pg<z['pages']
                t['max_pages']=max(t['max_pages'],z['pages'])
                t['pre_extra']+=extra
    need(not a,'missing earlier result')
    with (out/'ledger.csv').open('x',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    receipt=dict(batch=src,status='PASS',totals=dict(t),files=listing(out))
    dump(out/'receipt.json',receipt);print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
