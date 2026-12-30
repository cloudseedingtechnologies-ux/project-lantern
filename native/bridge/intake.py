"""Optional full integrity check. Read files with their original names in one directory.
Pass the Centered, CrossPage and Carry ZIPs, both Factor pieces and all five
PDF, verification JSON and .sha256 trios. Port32 is embedded in Factor."""
import json,hashlib,io,sys,zipfile
from pathlib import Path
def h(b):return hashlib.sha256(b).hexdigest()
def test(flag,s):
    if not flag:raise ValueError(str(s))
def main(base):
    checks={}
    files=sorted((Path(__file__).resolve().parent/'receipts').glob('*-verification.json'))
    test(len(files)==5,'receipts')
    p='Lantern-Desktop-Factor-v1.0.0.zip'
    parts=[(base/(p+ext)).read_bytes()for ext in ['.001','.002']]
    test([h(b)for b in parts]==['928bbd004560a5833281de586487bd525ccac121d294a88d07d33b71e2e735d6','e425bcdd6a304fb1b0aa02658d327dd77436664f1d38dba860241b0a319248d3'],'part')
    for fp in files:
        j=json.loads(fp.read_bytes())
        a=j['archive']
        name=a['archive']
        prefix=name[:-4]+'/'
        test(h((base/(name[:-4]+'.pdf')).read_bytes())==j['report_sha256'],'report')
        side=(base/(name+'.sha256')).read_bytes()
        test(h(side)==j['sidecar_sha256'] and side.split()[0].decode()==a['sha256'],'sidecar')
        loc='direct'
        if name==p:
            buf=b''.join(parts)
            loc='two raw pieces'
        elif 'Port32' in name:
            with zipfile.ZipFile(io.BytesIO(b''.join(parts)))as z:
                buf=z.read(p[:-4]+'/source/'+name)
            loc='embedded in Factor'
        else:buf=(base/name).read_bytes()
        test(len(buf)==a['size'] and h(buf)==a['sha256'],name)
        with zipfile.ZipFile(io.BytesIO(buf))as z:
            ns=set(z.namelist())
            test(len(ns)==len(z.namelist())==a['members'],name)
            m=prefix+'SHA256SUMS'
            block=z.read(m)
            test(h(block)==a['manifest_sha256'],'manifest')
            pins=[s.split(None,1) for s in block.decode().splitlines()]
            test(len(pins)==a['verified_internal_hashes'] and {prefix+f for _,f in pins}==ns-{m} and len(ns)==len(pins)+1,'coverage')
            for digest,f in pins:test(h(z.read(prefix+f))==digest,f)
        checks[name]=dict(origin=loc,archive_sha256=h(buf),entries=len(pins),receipt_sha256=h(fp.read_bytes()),pdf_and_sidecar='match')
    print(json.dumps(dict(archives=checks,entries_including_repeats=sum(i['entries'] for i in checks.values())),indent=2,sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]))
