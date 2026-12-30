"""Direct supplement replay of the selected 12 + 120 integral witnesses."""
from pathlib import Path
import gzip,hashlib,json,sys
from collections import Counter
base,add=(Path(k).resolve() for k in sys.argv[1:])
def check(x):
    if not x:raise ValueError('sign evidence')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for d,h in [(base,'31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d'),(add,'3829ec28acc19c28e743ebd9f72a0bc881e5c3ac0e969777b3eeffbf7a58b771')]:
    m=d/'SHA256SUMS'
    check(sha(m)==h)
    check(all(not (d/r[66:]).is_symlink() and sha(d/r[66:])==r[:64] for r in m.read_text().splitlines()))
p=add/'contact'
sys.path[:0]=[str(p),str(base/'post'),str(base/'scripts'),str(base/'example')]
import pressure,integral_reader as ir,followup
d,parts=pressure.source()
watch={x[1]:x[0] for x in json.loads((p/'history_kernel.json').read_bytes())['changed_branch_rows'] if x[2]=='NO_HOLD_NO'}
expected={x['key']:x for x in json.loads((p/'pressure.json').read_bytes())['records']}
seen={}
def test(t,rows,code=None):
    key=followup.trial.key(t,rows)
    if not code and key not in watch:return
    bank=followup.ref.make_bank(rows)
    v=ir.decide(bank,t,pressure.image,pressure.maps)
    check(v[1]=='NO' and v[3] and key not in seen)
    if code:
        check(followup.trial.words(v[0])==code==expected[key]['words'])
        cat='mixed' if expected[key]['mixed'] else 'direct'
    else:
        a=pressure.single.decide(bank,t,pressure.image,pressure.maps)
        b=pressure.centered.decide(bank,t,pressure.image)
        check(a[0]==b[0]==v[0] and b[1]=='NO' and a[1]=='HOLD')
        cat=watch[key]
    seen[key]=[cat,v[1],v[8]]
for mix in [False,True]:
    for m in range(3 if mix else 2,62 if mix else 63):test(*pressure.generate(d,parts,m,mix))
for r in map(json.loads,gzip.open(base/'stress/pairs.jsonl.gz')):test(r['T'],r['rows'])
for x in json.loads((base/'post/controls.json').read_bytes())['stress']['selected']:test(*followup.construct(x['k'],x['a']))
check(set(seen)==set(watch)|set(expected) and len(seen)==132)
print(json.dumps(dict(totals=Counter(x[0] for x in seen.values()),records=seen),sort_keys=True))
