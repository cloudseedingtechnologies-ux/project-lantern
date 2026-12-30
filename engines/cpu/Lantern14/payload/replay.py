"""Offline replay of the Lantern 14 study. Default is CPU Python only."""
import argparse,sys,subprocess,hashlib,io,stat,tempfile,zipfile
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
PIN='5199f67d3b8afd70a321265750b5eacd2b3147d0ee3e6a00411a956b10373f9b'
BASE='Lantern1164-20261227T200830Z-5b75d782d74e853b.zip'
def require(x,t):
    if not x:raise ValueError(t)
def original(scratch):
    data=(HERE/'parents'/BASE).read_bytes()
    require(hashlib.sha256(data).hexdigest()==PIN,'parent pin')
    require((HERE/'parents'/(BASE+'.sha256')).read_text().split()==[PIN,BASE],'parent checksum')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        require(len(names)==len(set(names))==33,'parent inventory')
        for item in z.infolist():
            name=item.filename;p=PurePosixPath(name)
            require(str(p)==name and not p.is_absolute() and '..' not in p.parts and chr(92) not in name,'path')
            require(stat.S_IFMT(item.external_attr>>16) in (0,stat.S_IFREG) and not item.is_dir(),'file type')
        checks=[s.split('  ',1) for s in z.read('SHA256SUMS').decode().splitlines()]
        require(len(checks)==32 and {n for h,n in checks}==set(names)-{'SHA256SUMS'},'manifest')
        for h,n in checks:require(hashlib.sha256(z.read(n)).hexdigest()==h,'member '+n)
        z.extractall(scratch)
    return scratch/'payload'
def run(script,*args):
    subprocess.run([sys.executable,'-IBS',str(script),*map(str,args)],cwd=script.parent,check=True)
def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--rebuild',action='store_true',help='Build and compare only the new C++ candidate')
    opt=arg.parse_args()
    with tempfile.TemporaryDirectory(prefix='lantern14-') as s:
        t=Path(s)
        parent=original(t/'parent')
        print('Parent archive pinned. Replaying its published baseline first.',flush=True)
        run(parent/'replay.py')
        sys.path.insert(0,str(parent))
        import replay as parent_replay
        require(Path(parent_replay.__file__).resolve()==parent/'replay.py','pin loader')
        parent_replay.verified_zip(parent_replay.EXPORT,'1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a',t/'input','',8)
        inputs=t/'input'/'payload'
        if opt.rebuild:run(HERE/'native.py',parent,inputs,t/'native')
        parent_replay.verified_zip(parent_replay.DESK,'bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279',t/'desk',parent_replay.DESK+'/',78)
        run(HERE/'extra_tail.py')
        run(HERE/'audit.py',parent,inputs,t/'desk'/parent_replay.DESK)
        print('PASS | prior binary64 budget + new proof 12/14 | tagged F5 extension 14/14 | real V72 HOLD')
if __name__=='__main__':main()
