"""One pre-reveal commitment followed by one independent local draw."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,sys,os
D=Path(__file__).resolve().parent
R=D.parent
L=D/'frozen.json'
S=D/'draw.json'
GEN='47d2c8b0bb87a503841b8b0de8cc03ce7c65624e2e17f7dcc16def67c207dd8b'
PANEL='ab252d921958b28e2d7980ff9f6aad65fd49bce908002b8c5d16d849f8201613'
SOURCE='d8aa4ca62ce482336a178c977672f4cbe8544604aa58027d4e3ae68c1714cd22'
PAIR='abbfb90aa4e91dc06e309d500bd4c9b0cecbfb60407db068cd91b77854c89b04'
def need(x):
    if not x:raise ValueError('pin')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,fields):
    data=(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),**fields),indent=2,sort_keys=True)+'\n').encode()
    with p.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
    need(data==p.read_bytes())
def declared():
    idx={}
    for name in ('lock.py','pairgrid.py','fold.py','meter.py','PROTOCOL.md'):
        idx['fold7/'+name]=sha(D/name)
    for base,h in [('fold_panel',PANEL),('pair_audit',PAIR),('source',SOURCE)]:
        mf=R/base/('Demand.SHA256SUMS'if base=='source'else'SHA256SUMS')
        need(sha(mf)==h)
        idx[str(mf.relative_to(R))]=h
        for line in mf.read_text().splitlines():
            a,n=line.split('  ',1)
            if base=='source':
                if not n.startswith(('demand6/','demand_ref/','demand_panel/','eager6/')):continue
                p=R/n
            else:p=R/base/n
            need(p.resolve().is_relative_to(R)and not p.is_symlink()and sha(p)==a)
            nm=str(p.relative_to(R))
            need(nm not in idx)
            idx[nm]=a
    need(idx['fold_panel/generate.py']==GEN)
    return idx
def check():
    need(json.loads(L.read_bytes())['files']==declared())
    r=json.loads(S.read_bytes())
    need(r['precommit']==sha(L)and len(bytes.fromhex(r['seed']))==32)
    return r['seed']
def main():
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not L.exists() and not S.exists())
        save(L,dict(files=declared()))
        need(json.loads(L.read_bytes())['files']==declared())
        save(S,dict(precommit=sha(L),seed=os.urandom(32).hex()))
    else:need(sys.argv[1:]==['check'])
    print(check(),sha(L),sha(S))
if __name__=='__main__':main()
