"""Copy sealed numerical evidence into a disposable directory for full readback."""
from pathlib import Path
import tempfile,sys,subprocess,hashlib
root=Path('.')
with tempfile.TemporaryDirectory(prefix='six-numerical-') as td:
    tmp=Path(td)
    for p in sorted(root.iterdir()):
        if p.is_file() and p.suffix in ['.json','.py','.jsonl','.csv','.sha256','.zip','.log','.md','.version','.lean'] and p.name not in ['numerical.log','PAYLOAD.sha256'] and p.name!='SHA256SUMS':
            (tmp/p.name).write_bytes(p.read_bytes())
    h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    inventory={p.name:h(p) for p in sorted(tmp.iterdir())}
    (tmp/'PAYLOAD.sha256').write_text(''.join(z+'  '+k+'\n' for k,z in inventory.items()))
    print('Disposable verification input digest',h(tmp/'PAYLOAD.sha256'),flush=True)
    subprocess.run([sys.executable,'-IBS','replay.py','--full','--lean',sys.argv[1]],cwd=tmp,check=True)
    assert all(h(tmp/k)==v for k,v in inventory.items())
