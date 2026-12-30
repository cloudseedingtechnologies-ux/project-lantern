"""Read-only first step for later deliveries. Hash original bytes before any parser.
python3 -IBS audit/pin_guard.py build4 /private/received.zip
python3 -IBS audit/pin_guard.py addendum /private/received.jsonl
A successful check identifies bytes only. This program does not open the ZIP structure.
"""
from pathlib import Path
import os,stat,sys,hashlib,json
PINS={
    'build4':'b4d5127277217261455bc5f92a36a2a7b117e5e44a23188e1c6644c8e4e61749',
    'addendum':'925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478',
    'carbon413-header':'7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa',
    'rc1':'bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279',
    'rc2-preflight.1':'d9c810b2a6c77dc72b07253abcdba6cbeb74d2b7903c4afda1e9787dacc65095'}
def pin(name,p):
    want=PINS[name]
    if not p.exists(): return dict(kind=name,expected=want,status='HOLD',reason='not present')
    if p.is_symlink() or not stat.S_ISREG(p.lstat().st_mode):
        return dict(kind=name,expected=want,status='HOLD',reason='not a regular original file')
    def stamp(s):return s.st_dev,s.st_ino,s.st_mtime_ns,s.st_ctime_ns,s.st_size
    result=dict(kind=name,expected=want)
    with p.open('rb') as f:
        before=stamp(os.fstat(f.fileno()))
        got=hashlib.file_digest(f,'sha256').hexdigest()
        last=stamp(os.fstat(f.fileno()))
    if before!=last or stamp(p.lstat())!=before:
        result.update(status='HOLD',reason='changed while reading')
    else:
        result.update(status='PIN_MATCH_ONLY' if got==want else 'FAIL',bytes=before[-1],observed=got)
    return result
if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in PINS:raise SystemExit('usage: pin_guard.py {'+', '.join(PINS)+'} FILE')
    record=pin(sys.argv[1],Path(sys.argv[2]))
    print(json.dumps(record,indent=2))
    raise SystemExit(0 if record['status']=='PIN_MATCH_ONLY' else 2)
