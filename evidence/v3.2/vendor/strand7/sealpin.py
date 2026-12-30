"""One pre-reveal commitment followed by one independent local draw."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,sys,os
D=Path(__file__).resolve().parent
R=D.parent
L=D/'frozen.json'
S=D/'draw.json'
GEN='c26e38cf9eb21851c4e3a4d380f49159d4a96194714fb05275db405ff504ced5'
PANEL='f45e5c2ade545d1d4ffd4c192bbc1c8f5f89e8fe9df16e7deb2c6e874d54959c'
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
    for name in ('sealpin.py','reader.py','count.py','wire.py','tariff.py','PROTOCOL.md','grade.py'):
        idx['strand7/'+name]=sha(D/name)
    fold=R/'fold7'
    need(sha(fold/'frozen.json')=='eb8ed11fa99b8a10e3f69b08129352447c4ec432d44b229b9c46c785d60891ed'and sha(fold/'draw.json')=='99e586ab3921de7396e2a9dde0e816fbfb500a005391067ef1e55c7fcb7be4fb')
    for n,h in json.loads((fold/'frozen.json').read_bytes())['files'].items():
        need(sha(R/n)==h)
        idx[n]=h
    for n in ('frozen.json','draw.json','grade.py','speed.py'):idx['fold7/'+n]=sha(fold/n)
    for base,h in [('strand_panel',PANEL)]:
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
    need(idx['strand_panel/generate.py']==GEN)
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
