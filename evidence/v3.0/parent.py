"""Optional full projection readback against Desktop's unchanged original release."""
import sys,zipfile,hashlib,csv,io
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def check(file):
    with open(file,'rb')as f:
        need(hashlib.file_digest(f,'sha256').hexdigest()=='0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b','archive')
    with zipfile.ZipFile(file)as z:
        prefix='Lantern-Desktop-Factor-v1.0.0/'
        def raw(p):return z.read(prefix+p)
        need(raw('SHA256SUMS')==(R/'in/Factor.index').read_bytes(),'manifest')
        for p in (R/'in/records').glob('*/*'):
            need(raw(str(p.relative_to(R/'in')))==p.read_bytes(),'input '+p.name)
        data=io.StringIO()
        cols='raw q method feasible nearest result words credits tree'.split()
        w=csv.DictWriter(data,cols,extrasaction='ignore',lineterminator='\n');w.writeheader()
        t=0
        for tag in ['All','SealGrid','RelayGrid','Side']:
            for letter,m in [('w','Zero102'),('z','Factor498'),('j','Port32')]:
                if letter=='j' and tag=='Side':continue
                with z.open(prefix+'records/'+letter+tag+'/ledger.csv') as f:
                    for r in csv.DictReader(io.TextIOWrapper(f)):
                        if r['method']==m:w.writerow(r);t+=1
        need(t==18944 and data.getvalue().encode()==(R/'in/originals.csv').read_bytes(),'projection')
    print('PASS | Parent ZIP, manifest, raw panels and 18,944 original records')
if __name__=='__main__':check(sys.argv[1])
