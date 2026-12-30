"""Offline optional numerical check. No downloads, producer programs or hardware access."""
import os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'scripts'))
from sealed import dump, need
from trace import cases, math_audit, ORIGINAL, AUDIT
from five import evaluate

def main():
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit('usage: python3 -IBS verify_five.py FLAT_RKV_DIRECTORY NEW_RECEIPT.json')
    path=Path(sys.argv[1]);target=Path(sys.argv[2])
    need(path.is_dir() and not path.is_symlink(),'expected a directory of five originals')
    need(not target.exists() and not target.is_symlink() and target.parent.is_dir(),'need a new receipt filename')
    need(not target.resolve().is_relative_to(path.resolve()),'write receipt outside the original data folder')
    _,_,_,selected,_,_,_,lines,rows=cases(root)
    for r in rows.values():math_audit(r)
    result=evaluate(path,selected,rows)
    for r in result['rows']:
        k=r['file'],r['layer'],r['query_head']
        r.update({d+'_line_sha256':lines[d][k] for d in lines})
    result.update(scope='V72.3-Audit replay only, 15 unique inputs, identical recorded z on both devices',
        original_sha256=ORIGINAL,auditor_sha256=AUDIT,
        rule='100 ||z-y||^2 <= ||y||^2, including exact zero. Both aggregate charges tested independently.',
        historical_returns='UNOBSERVED',real_V72='HOLD',python=sys.version.split()[0])
    dump(target,result)
    print(result['state'],len(result['rows']),'rows.',len(result['inputs_with_issues']),'input issues.')
    return {'PASS':0,'FAIL':1,'HOLD':3}[result['state']]

if __name__=='__main__': raise SystemExit(main())
