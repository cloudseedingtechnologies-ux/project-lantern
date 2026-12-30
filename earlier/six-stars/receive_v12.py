"""Local receiver for the exact v1.2 archive AND a reviewed numerical export.
Reads, never executes, the original ZIP. Creates a new directory. No network.
Self-tests use a synthetic matrix, not the private archive or its six cases.
"""
import csv,sys,io,json,hashlib,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from solver import solve,load,need
from verify import verify,obj
from screen import screened
from independent import oracle
PIN='758e2a402b02ef5276fd9cf567cb50e01eb565af29cfb179addd1cf8b35be46c'
def sha(data):return hashlib.sha256(data).hexdigest()
def get_csv(path):
    data=Path(path).read_bytes()
    need(len(data)==77426 and sha(data)==PIN,'v1.2 ZIP does not match pinned bytes')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        need(len(z.namelist())==len(set(z.namelist()))==54 and z.testzip() is None,'archive inventory')
        names=[j for j in z.namelist() if j.split('/')[-1]=='decisions.csv' and '.astralis' not in j.split('/')]
        need(len(names)==1,'one unambiguous archived decisions.csv is required')
        raw=z.read(names[0])
        rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
        need(len(rows)==241 and all(len(v)==len(rows[0]) for v in rows),'inspect decisions.csv layout')
    return raw,rows
def inventory(rows,inputs,labels):
    need(len(rows)==241 and len(inputs)==len(labels)==240,'240 rows required')
    seen=set(); old=good=0
    for index,(x,l) in enumerate(zip(inputs,labels,strict=True),1):
        need(x['id'] not in seen and l['id']==x['id'],'case order or duplicate')
        seen.add(x['id'])
        need(set(l)=={'id','row','safe','accepted256','original_fields'} and
             type(l['row']) is int and l['row']==index and l['original_fields']==rows[index],'CSV row mismatch')
        need(type(l['safe']) is bool and type(l['accepted256']) is bool,'use Booleans')
        need(l['safe'] or not l['accepted256'],'unexpected prior false acceptance')
        old+=l['accepted256'];good+=l['safe']
    need((old,good)==(154,160),'v1.2 counts mismatch')
def calculate(cases,labels,dst):
    six=[]; total=0; correct=0; peak=0; oracle_matches=0
    with (dst/'direct.jsonl').open('x') as direct,(dst/'answers.jsonl').open('x') as out,(dst/'comparison.csv').open('x',newline='') as f:
        table=csv.writer(f)
        table.writerow(['id','prior_safe','prior_256','exact_max','guard','full','prefixes','peak','cap256','screen_plus_cap','tree_sha256','coordinate_max','coordinate_bits'])
        for idx,(x,l) in enumerate(zip(cases,labels,strict=True),1):
            # The old labels do not enter search or the proof checker.
            path=dst/f'{idx:06d}.tree'
            with path.open('xb') as w:r=solve(x,write=w.write)
            with path.open('rb') as stream:verify(x,r,stream)
            independent=oracle.evaluate(x)
            direct.write(json.dumps(independent,sort_keys=True)+'\n')
            oracle_matches+=int(independent['best']==r['maximum'])
            short=solve(x,256); other=screened(x)
            ok=r['verdict']=='PASS'; correct+=int(ok==l['safe'])
            peak=max(peak,r['peak_prefixes']);total+=r['nodes']
            rec=[x['id'],l['safe'],l['accepted256'],r['maximum'],r['guard'],r['verdict'],
                 r['nodes'],r['peak_prefixes'],short['verdict'],other['verdict'],sha(path.read_bytes()),independent['best'],independent['bits']]
            table.writerow(rec)
            if l['safe'] and not l['accepted256']:six.append(dict(id=x['id'],verdict=r['verdict'],prefixes=r['nodes'],peak=r['peak_prefixes'],cap256=short['verdict'],screen_plus_cap=other['verdict']))
            out.write(json.dumps(r,sort_keys=True)+'\n')
    return dict(rows=len(cases),coordinate_matches=oracle_matches,matches=correct,total_prefixes=total,peak=peak,six=six)
def run(archive,normalized,metadata,output):
    raw,rows=get_csv(archive)
    case_bytes=Path(normalized).read_bytes();label_bytes=Path(metadata).read_bytes()
    cases=[load(s) for s in case_bytes.splitlines()]
    old=[obj(s) for s in label_bytes.splitlines()]
    inventory(rows,cases,old)
    dst=Path(output);dst.mkdir(mode=0o700,exist_ok=False)
    result=calculate(cases,old,dst)
    result.update(archive=PIN,csv_sha256=sha(raw),normalized_sha256=sha(case_bytes),metadata_sha256=sha(label_bytes),
                  limitation='Externally confirm physical export, scaling, row identity and label semantics before attributing results to v1.2.')
    text=json.dumps(result,sort_keys=True,indent=2)+'\n'
    (dst/'summary.json').write_text(text)
    print(text)
    need(result['coordinate_matches']==240,'coordinate verifier mismatch. Preserve output and investigate.')
    need(result['matches']==240,'mismatched labels. Preserve output and investigate.')
if __name__=='__main__':
    if len(sys.argv)!=5: raise SystemExit('usage: python3 -IBS receive_v12.py ARCHIVE.zip cases.jsonl labels.jsonl NEW_OUT')
    run(*sys.argv[1:])
