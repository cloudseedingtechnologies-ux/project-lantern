"""Run from payload with python3 -IBS replay.py. Never compile or execute archived 407."""
import argparse,hashlib,io,stat,subprocess,sys,tempfile,zipfile,zlib,json
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
DESK='Lantern-Evidence-Auditor-v1.3.0-rc1'
EXPORT='LanternInputs-20261227T193738Z-21105ae574e3ef96'
def require(ok,reason):
    if not ok:raise ValueError(reason)
def sha(data):return hashlib.sha256(data).hexdigest()
def verified_zip(id,expected,base,root,n):
    data=(HERE/'parents'/(id+'.zip')).read_bytes()
    require(sha(data)==expected,id+' digest')
    require((HERE/'parents'/(id+'.zip.sha256')).read_text().split()==[expected,id+'.zip'],id+' sidecar')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        require(len(names)==len(set(names))==n,id+' member set')
        for a in z.infolist():
            p=PurePosixPath(a.filename)
            require(not p.is_absolute() and '..' not in p.parts and str(p)==a.filename and chr(92) not in a.filename,'name')
            require(stat.S_IFMT(a.external_attr>>16) in (0,stat.S_IFREG) and not a.is_dir(),'file type')
        manifest=root+'SHA256SUMS'
        entries=[l.split('  ',1) for l in z.read(manifest).decode().splitlines()]
        require(len(entries)==n-1 and {root+s for h,s in entries}==set(names)-{manifest},'manifest coverage')
        for h,s in entries:require(sha(z.read(root+s))==h,s+' checksum')
        z.extractall(base)
    print(id,'verified',n-1,'manifest entries',flush=True)
def run(script,*args):
    subprocess.run([sys.executable,'-IBS',str(HERE/script),*map(str,args)],cwd=HERE,check=True)
def raw(d):return zlib.decompress((d/'capture.zlib').read_bytes())
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild',action='store_true',help='recompile the new CPU candidate only')
    opt=parser.parse_args()
    results=HERE/'results'
    with tempfile.TemporaryDirectory(prefix='lantern1164-') as tmp:
        t=Path(tmp)
        verified_zip(EXPORT,'1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a',t/'input','',8)
        inputs=t/'input'/'payload'
        if opt.rebuild:
            native=t/'native'
            run('stream.py',inputs,native)
            require(raw(native)==raw(results),'new capture differs')
            for tag in ['O3','O0','ubsan']:run('extras.py',results,native/tag)
            print('All three new builds reproduced the recorded transcripts.',flush=True)
        run('recheck.py',results,inputs)
        require(sha((HERE/'parents'/(DESK+'-verification.json')).read_bytes())=='71390566f30a3c59eb597f4977f2e1c8de873d85be3deed9e55d11d689bb5dac','Desktop receipt')
        verified_zip(DESK,'bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279',t/'desk',DESK+'/',78)
        run('desktop_check.py',t/'desk'/DESK,inputs,results)
        run('summary.py',t/'desk'/DESK,results)
        run('extras.py',results)
        v=json.loads((results/'verdict.json').read_bytes())
        require(v['recovered']==1164 and v['full']=={'PASS':2748,'NO_DELIVERY':960},'counts')
        print('PASS | 1164 of 1164 recovered | 2748 fully certified | 960 withheld | real V72 HOLD')
if __name__=='__main__':main()
