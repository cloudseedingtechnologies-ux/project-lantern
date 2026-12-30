"""Creates new, exclusive records only. Normal replay must use the existing draw.json."""
import hashlib,secrets,json
from pathlib import Path
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
    paths=['kernel26.py','reader26.py','panels.py','ref26.py','inputs26.py','checks26.py','run26.py','PLAN.md','PANELS.md','REFEREE.md','draw_once.py']
    for d in ('prior','development'):
        paths.extend(str(f) for f in Path(d).rglob('*') if f.is_file())
    p=Path("freeze.json");s=Path('draw.json')
    if s.exists() or p.exists():raise FileExistsError('retain existing draw')
    with p.open('x') as f:json.dump({k:digest(Path(k))for k in sorted(paths)},f,sort_keys=True,indent=2)
    h=digest(p)
    with s.open('x') as f:json.dump(dict(freeze=h,seed=secrets.token_hex(32)),f,sort_keys=True)

