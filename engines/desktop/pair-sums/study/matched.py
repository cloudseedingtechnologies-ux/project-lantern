"""Rejoin the 50 originals to Cobalt's partial records and both full replay outputs.
Read-only. This checks agreement of records. Use replay.py to recalculate the intervals."""
from pathlib import Path
import csv,sys,hashlib,gzip,zipfile,json,io,re
ROOT=Path(__file__).resolve().parents[1]
def check(ok,detail):
    if not ok:raise ValueError(detail)
def index(it,key,n):
    ret={}
    for r in it:
        k=key(r)
        check(k not in ret,'duplicate key')
        ret[k]=r
    check(len(ret)==n,'wrong coverage')
    return ret
def key(r):return tuple(r['key'])
def decoded(r):return tuple(json.loads(r['key']))
def floats(xs):
    check(all(type(x) in (float,int) and int(x)==x and 0<=x<2**53 for x in xs),'decimal endpoint')
    return [int(x) for x in xs]
def lines(p):
    with (gzip.open if p.endswith('.gz') else open)(ROOT/p,'rt',encoding='utf-8') as f:
        for l in f:yield json.loads(l)
def csvlist(k):
    with open(ROOT/k,encoding='utf-8',newline='') as f:yield from csv.DictReader(f)
def render():
    z,=(ROOT/'drive').glob('Lantern_V2_4_*.zip')
    check(hashlib.sha256(z.read_bytes()).hexdigest()=='f667cf1afaafcf05ad0ebe806512869f6cfbb7959bcc3104e8a14b7d09f984ac','Cobalt input')
    with zipfile.ZipFile(z) as a:
        original=json.loads(a.read('v24_experiments/expB_50_strict_misses_replacement.json'))
    cobalt=index(original['records'],key,50)
    rebuilt=index(lines('comparisons/same50.jsonl'),key,50)
    hist=index(enumerate(lines('history/main/decisions.jsonl'),1),lambda x:key(x[1]),1728)
    picked=index((r for r in lines('integration/run/decisions.jsonl.gz') if key(r) in hist),key,1728)
    capped=index((r for r in lines('cap/prior/decisions.jsonl.gz') if key(r) in hist),key,1728)
    scored=index((r for r in lines('integration/score/rows.jsonl.gz') if key(r) in hist),key,1728)
    short=index((r for r in csvlist('cap/prior_scores/cases.csv') if decoded(r) in hist),decoded,1728)
    ids=lambda r:(r['batch'],r['family'],*map(int,[r['prefix'],r['draw'],r['radius'],r['gain']]))
    published=index(csvlist('confirm/development/same50.csv'),ids,50)
    check(cobalt.keys()==rebuilt.keys()==published.keys(),'miss key mismatch')
    table=[]
    for k,(line,b) in hist.items():
        x,y,s,t=picked[k],capped[k],scored[k],short[k]
        check(x['id']==y['id']==s['id']==t['id'] and x['old_hex']==y['old_hex']==b['old_hex'],'identity')
        check(s['status']==t['status']=='PASS' and not s['bad_claim'] and not s['wrong_change'],'unverified answer')
        check(x['hex']==y['hex'] and x['terms']==y['terms']==s['terms']==int(t['terms']),'capped answer')
        check(0<=x['terms']<=127 and len(bytes.fromhex(x['hex']))==128,'width')
        wrong=k in cobalt
        check(wrong==(s['truth']=='FAIL')==(t['truth']=='FAIL')==(x['hex']!=x['old_hex']),'old classification')
        check(x['original']==y['original']==b['results']['old']['status']==('MISS' if wrong else 'PASS'),'sign')
        if t['from385']:check(int(t['from385'])==line,'wrong source line')
        if not wrong:continue
        c,h,r=cobalt[k],rebuilt[k],published[k]
        check(line==c['receipt_line']==h['receipt_line'] and t['from385'],'wrong row')
        check(h['old']==x['old_hex'] and h['rebuilt']==b['results']['direct']['hex'],'reconstruction mismatch')
        check(all(re.fullmatch('[0-9a-f]{256}',s1) for s1 in (h['old'],h['rebuilt'],x['hex'])),'BF16 words')
        check(c['old_bf16_hex']==h['old'][:32]+'...' and c['new_bf16_hex']==h['rebuilt'][:32]+'...','prefix')
        check(c['replacement_terms']==h['rebuilt_terms']==int(r['Cobalt_terms']),'old cost')
        check(x['terms']==int(r['new_terms']) and x['attempted']==int(r['new_attempts']),'new cost')
        lo,hi=s['lower_ppq'],s['upper_ppq']
        old=h['old_interval'];ref=h['rebuilt_interval']
        check(old==floats(c['old_d64_rel_err_interval'])==s['original_ppq'],'old interval')
        check(ref==floats(c['replacement_rel_err_interval'])==[int(r['Cobalt_rebuilt_'+u+'_ppq']) for u in ('low','high')],'reconstruction interval')
        check([lo,hi]==[int(r['new_'+u+'_ppq']) for u in ('low','high')]==[int(t['lower_ppq']),int(t['upper_ppq'])],'new interval')
        check(0<=lo<=hi<ref[0]<=ref[1]<=10**14<old[0]<=old[1] and hi*200<=10**15,'strict improvement')
        table.append(dict(line=line,batch=k[0],family=k[1],rows=k[2],draw=k[3],T=k[4],gain=k[5],
                  original_lo_ppq=old[0],original_hi_ppq=old[1],cobalt_rebuilt_lo_ppq=ref[0],
                  cobalt_rebuilt_hi_ppq=ref[1],desktop_lo_ppq=lo,desktop_hi_ppq=hi,
                  cobalt_terms=h['rebuilt_terms'],desktop_terms=x['terms'],desktop_attempted=x['attempted'],
                  cobalt_observed_8=c['new_bf16_hex'][:32],original_64=h['old'],cobalt_rebuilt_64=h['rebuilt'],
                  desktop_64=x['hex'],desktop_id=x['id']))
    check(len(table)==50 and sum(a['cobalt_terms'] for a in table)==3412 and sum(a['desktop_terms'] for a in table)==2963,'table')
    check(sum(a['desktop_attempted'] for a in table)==3111,'attempted')
    defer=[x for x in short.values() if x['from385']]
    check(len(defer)==385,'deferred')
    for cap,kept,rep in [(0,324,0),(16,333,11),(32,333,22),(64,333,24),(96,333,39),(128,335,50)]:
        check([sum(int(a['terms'])<=cap and a['action']==kind for a in defer) for kind in ('kept','replaced')]==[kept,rep],'caps')
    o=io.StringIO()
    w=csv.DictWriter(o,fieldnames=list(table[0]),lineterminator='\n')
    w.writeheader();w.writerows(table)
    return o.getvalue().encode()
if __name__=='__main__':
    out=render()
    if sys.argv[1:]==['--csv']:sys.stdout.buffer.write(out)
    elif len(sys.argv)==1:
        check(out==(ROOT/'reports/matched50.csv').read_bytes(),'table bytes')
        print('PASS  1,728 original vectors | 385 deferred | 50 disjoint improvements | 8 archived Cobalt words each')
        print(hashlib.sha256(out).hexdigest()+'  reports/matched50.csv')
    else:raise SystemExit('Usage: python3 -IBS study/matched.py [--csv]')
