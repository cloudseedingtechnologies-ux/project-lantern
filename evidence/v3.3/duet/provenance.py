"""Verify upstream evidence included here, or all files when given the original external ZIP."""
from pathlib import Path
from collections import Counter
import sys,csv,hashlib,json,zipfile
R=Path(__file__).resolve().parent
PIN='0dd0db7223b8dccfe799fc3117259ba493f68b930ab5bbe2f1b5a59383a80c66'
def h(x):return hashlib.sha256(x).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def review(archive=None):
    b=(R/'upstream-receipt.json').read_bytes()
    need(h(b)=='263a07271364977ac48251682357d0049de10fcf6e082e181c937ae6e6998316','receipt')
    v=json.loads(b);a=v['archive'];res=v['results']
    q=(R/'upstream-sidecar.txt').read_bytes()
    need(v['verification']=='PASS' and h(q)==v['sidecar_sha256'] and q.decode().split()==[PIN,a['archive']] and a['sha256']==PIN,'sidecar')
    m=(R/'upstream-inventory.txt').read_bytes()
    need(h(m)==a['manifest_sha256'],'inventory')
    pairs=[s.split('  ',1)for s in m.decode().splitlines()]
    entries={k:u for u,k in pairs}
    need(len(entries)==len(pairs)==a['verified_internal_hashes']==332,'members')
    need(entries['output/pdf/'+v['artifact']+'.pdf']==v['report_sha256'],'report')
    for f in (R/'src').rglob('*.py'):
        need(entries[f.relative_to(R/'src').as_posix()]==h(f.read_bytes()),f)
    for file,key in [('upstream-seals.csv','tables/seals.csv'),('upstream-prefix.csv','tables/prefix.csv'),('upstream-binding.json','controls/binding8.json')]:
        need(h((R/file).read_bytes())==entries[key],file)
    if archive:
        need(h(archive.read_bytes())==PIN and archive.stat().st_size==a['size']==19582820,'external ZIP')
        with zipfile.ZipFile(archive)as z:
            root=v['artifact']+'/'
            need(z.testzip() is None and len(z.namelist())==a['members']==333 and z.read(root+'SHA256SUMS')==m,'CRC')
            for k,u in entries.items():need(h(z.read(root+k))==u,k)
    full=json.loads((R/'full-replay.json').read_bytes())
    need(full['manifest']['digest']==a['manifest_sha256'] and full['scope']=='full'and
        full['status']=='PASS'and len(full['steps'])==17 and full['table_matches']==8 and
        full['stored_decisions']==res['Union']['calls']==56800 and full['artifacts']==30,'full replay')
    need(len(res['peer_outputs'])==8 and all(full['steps'][k]['stdout_sha256']==u
        for k,u in res['peer_outputs'].items()),'peer outputs')
    rows=list(csv.DictReader((R/'upstream-seals.csv').read_text().splitlines()))
    prior=(R/'desktop-raw-hashes.txt').read_text().splitlines()
    need(sorted(t['raw']for t in rows)==prior and len(rows)==len(set(prior))==res['streams']==1775,'streams')
    aliases=Counter(t['tree']for t in rows)
    need(len(aliases)==res['total_distinct_packets']==1533 and sum(n>1 for n in aliases.values())==res['repeated_packets']==109,'aliases')
    for k in ('calls','YES','IMPOSSIBLE','ties'):
        need(sum(res[p][k]for p in ('Fresh','Additional','Archived'))==res['Union'][k],k)
    fresh=[t for t in rows if t['panel']=='Duet'];need(len(fresh)==48,'fresh')
    for row in csv.DictReader((R/'upstream-prefix.csv').read_text().splitlines()):
        if row['H']=='32' and row['method']in ('Duet','DuetLocal','EagerReuse'):
            need(int(row['cold'])==sum(int(t[row['method']])for t in fresh)+int(row['init'])+res['Fresh']['fee'],'cold')
            need(int(row['reads'])==48*(20480+32*512)+int(row['public_seal']),'reads')
            need(int(row['YES'])==1444 and int(row['IMPOSSIBLE'])==92 and int(row['HOLD'])==0,'delivery')
if __name__=='__main__':
    review(Path(sys.argv[1]) if len(sys.argv)>1 else None)
    print('Duet provenance PASS')
