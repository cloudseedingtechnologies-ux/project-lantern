"""Check recorded truth and controls. Optionally regenerate and compare archive labels by key."""
from pathlib import Path
import collections,csv,struct,json,runpy,sys,zipfile
base=Path(__file__).resolve().parent
lib=runpy.run_path(str(base/'oracle.py'))
check,sha,decide,units,rnd=(lib[k]for k in ['check','sha','decide','units','rnd'])
TRUTH='77779c4a418207319ccea781e13663b536813bc77cb1e2d7c40ead365b674bb7'
LABELS={
'All':'55accf562ec199e26425122538e90c9ae0aaeaf41624d449b29a14367ebadb99',
'SealGrid':'02a5e7cf64f2f235cba647675d50512bf43c6e7a5b0c49ec39bf4c6f6b164725',
'RelayGrid':'05aa0dbbfa0a2c37396354addedd06ba4507c8c81fd0e436ce9a62c72492c1a5',
'Side':'fa28179e7fab2d4fd71c28b575579ce3d6656d34bbbf541e5cf634b9d963796d'}
def controls():
    def wire(rows):return b''.join(struct.pack('<5h',*r)for r in rows)
    tests=[]
    def test(tag,value):check(value,tag);tests.append(tag)
    z=wire([(-7,-128,5,0,1),(-7,128,-5,0,-1),(8,1,-6,5,7),(8,-1,6,-5,-7)]*512)
    test('zero',decide(z,16)['words']=='0000 0000 0000 0000')
    test('zero signs',decide(z,-16,[32768]*4)['verdict']=='YES')
    test('zero vs subnormal',decide(z,-1,[0,0,0,1])['verdict']=='FAIL')
    y=wire([(-128,80,0,0,0),(128,80,0,0,0)]*1024)
    t=decide(y,-3,[0x3f30,0,0,0])
    test('exact 1/10 contact',t['verdict']=='YES' and t['method']=='identity')
    test('next word fails',decide(y,-3,[0x3f31,0,0,0])['verdict']=='FAIL')
    test('closer word passes',decide(y,-3,[0x3f2f,0,0,0])['verdict']=='YES')
    test('contact plus one tiny coordinate',decide(y,-3,[0x3f30,1,0,0])['verdict']=='FAIL')
    v=wire([(k,64,-64,64,-64)for k in (-1,1)for _ in range(256)]+[(k,64,-64,65,-65)for k in (-1,1)for _ in range(512)]+[(k,65,-65,65,-65)for k in (-1,1)for _ in range(256)])
    test('proportional ties',decide(v,-7)['words']=='3f00 bf00 3f02 bf02')
    for index in range(0x7f7f):
        n=units(index)+units(index+1)
        target=index+(index%2)
        check(rnd(n,2)==target and rnd(-n,2)==32768+target,'tie')
        check(rnd(2*n-1,4)==index and rnd(2*n+1,4)==index+1,'flanks')
    for label,call in [('NaN',lambda:decide(y,1,[0x7fc0]*4)),('missing word',lambda:decide(y,1,[0]*3)),('query 0',lambda:decide(y,0)),('query 17',lambda:decide(y,17)),('short',lambda:decide(y[:-1],3)),('key range',lambda:decide(wire([(129,0,0,0,0)]*2048),3))]:
        try:call()
        except ValueError:tests.append(label+' rejected')
        else:raise ValueError('accepted '+label)
    return {'named':tests,'signed_adjacent_midpoints':2*0x7f7f,'positive_midpoint_flanks':2*0x7f7f}
def summary(rows):
    out={k:dict(collections.Counter(r[k]for r in rows))for k in ['panel','verdict','bits','method']}
    out['classes']={}
    for cols in [('words',),('words','q'),('words','q','panel')]:
        groups=collections.defaultdict(collections.Counter)
        for r in rows:groups[tuple(r[k]for k in cols)][r['verdict']]+=1
        mixed=[g for g in groups.values()if len(g)>1]
        out['classes']['+'.join(cols)]={'groups':len(groups),'mixed':len(mixed),'mixed_requests':sum(sum(g.values())for g in mixed),'minimum_binary_errors':sum(min(g.values())for g in mixed)}
    return out
def main(archive=None):
    b=(base/'truth.csv').read_bytes()
    check(sha(b)==TRUTH,'truth')
    rows=list(csv.DictReader(b.decode().splitlines()))
    allkeys={(r['raw'],int(r['q'])):r for r in rows}
    check(len(allkeys)==len(rows)==208*32,'keys')
    for r in rows:
        l,u=[int(r[k].split('p')[0])for k in ('margin_lo','margin_hi')]
        check((r['verdict']=='YES' and l>=0)or(r['verdict']=='IMPOSSIBLE'and u<0),'margin')
    result={'grid':summary(rows),'controls':controls(),'truth_sha256':sha(b)}
    if archive:
        check(lib['build'](archive)==b,'receipt independent raw regeneration')
        unresolved=set(allkeys)
        with zipfile.ZipFile(archive)as z:
            for tag,pin in LABELS.items():
                raw=z.read('Lantern-Desktop-Factor-v1.0.0/records/w'+tag+'/ledger.csv')
                check(sha(raw)==pin,'ledger pin '+tag)
                for r in csv.DictReader(raw.decode().splitlines()):
                    key=(r['raw'],int(r['q']))
                    check(key in unresolved and r['method']=='Zero102','unexpected key')
                    unresolved.remove(key)
                    u=allkeys[key]
                    check(u['verdict']==r['result'] and u['words']==r['nearest'],'mismatch')
                    if u['verdict']=='YES':check(u['words']==r['words'],'delivery')
        check(not unresolved,'missing key')
        result['archive']={'regeneration':'exact','verdict_and_nearest_matches':len(rows),'ledger_hashes':LABELS}
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main(*sys.argv[1:])
