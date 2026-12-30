"""Numerical vote on a supplied V72.3 RKV1 head and an actual 64-word proposed output.
Reports digests and checks optional independently supplied pins. No custody, proof or native credit.
Exit 0 PASS, 1 FAIL, 2 invalid input, 3 HOLD. Read only.
"""
import sys,json,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from referee import FORMATS,project,group,decision,need,sha
from linear import vote

def score(raw,head,mode,z,expected_input=None,expected_answer=None):
    a,b=sha(raw),sha(z)
    if expected_input is not None:need(a==expected_input,'wrong RKV1 pin')
    if expected_answer is not None:need(b==expected_answer,'wrong final vector pin')
    t=project(raw,head);g=group(t)
    quick=vote(g,z,mode)
    extra=decision(g,z,mode) if len(g)<=96 else None
    sure={q['status'] for q in (quick,extra) if q and q['status']!='HOLD'}
    status=next(iter(sure)) if len(sure)==1 else 'HOLD'
    return dict(file_sha256=a,output_sha256=b,stored_sha256=sha(t),query_head=head,mode=mode,status=status,
                independently_supplied_input_pin_checked=expected_input is not None,
                independently_supplied_output_pin_checked=expected_answer is not None,
                scale='1',tolerance='1/10',distinct_scores=len(g),linear=quick,polynomial=extra,
                method_conflict=len(sure)>1,request_binding_and_proof='HOLD',scope='numerical accuracy only')
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('rkv1',type=Path)
    ap.add_argument('head',type=int)
    ap.add_argument('mode',choices=FORMATS)
    ap.add_argument('z64le',type=Path)
    ap.add_argument('--rkv-sha256')
    ap.add_argument('--z-sha256')
    a=ap.parse_args()
    try:
        r=score(a.rkv1.read_bytes(),a.head,a.mode,a.z64le.read_bytes(),a.rkv_sha256,a.z_sha256)
    except (ArithmeticError,OSError,ValueError) as e:
        print(json.dumps(dict(status='INVALID',message=str(e)),sort_keys=True));return 2
    print(json.dumps(r,sort_keys=True));return {'PASS':0,'FAIL':1,'HOLD':3}[r['status']]
if __name__=='__main__':raise SystemExit(main())
