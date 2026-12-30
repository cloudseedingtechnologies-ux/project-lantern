"""Small semantic unit tests of v1 correctness. These do not replace any
observer files or run through full benchmark ranking. Values are synthetic."""
from fractions import Fraction as F
from pathlib import Path
import json,runpy,sys,math
def run(src):
 v=src/'fixtures'/'valid'
 a=runpy.run_path(str(src/'auditor'/'lantern.py'))
 def read(name):return json.loads((v/name).open().readline())
 event=read('events.jsonl')
 obs=read('witness.jsonl')
 spec=json.loads((v/'plan.json').read_bytes())['contract']
 # Exact reference y=1 and returned z=1. An independent loose interval
 # [1-1e-7,1+1e-7] yields a 1 ppm upper ceiling. Proof is exact.
 h=F(1,10**7);upper=math.ceil(10**6*h/(1-h))
 if upper!=1:raise ArithmeticError
 results={}
 cases=[('loose_upper','certified','pass',True,upper,'certified',0),
        ('loose_upper_equal_bound','certified','pass',True,upper,'certified',1),
        ('exact_limit','certified','pass',False,100000,'certified',100000),
        ('unknown_reference','certified','pass',False,None,'certified',0),
        ('fp_inconclusive','fp','pass',True,None,'inconclusive',None),
        ('hp_inconclusive','high_precision','unverified',True,None,'inconclusive',None),
        ('hp_fails','high_precision','fail',True,100001,'inconclusive',None),
        ('hp_pass','high_precision','pass',False,90000,'inconclusive',None),
        ('hp_conflict_fp','fp','pass',True,100001,'inconclusive',None),
        ('failed_proof','certified','fail',True,0,'failed',None)]
 for name,gate,status,fp,hp,cert,bound in cases:
  q=dict(event,correctness_status=status,certification_status=cert)
  w=dict(obs,fp_agree=fp,hp_error_ppm=hp,certificate=cert,proof_checked=(cert=='certified'),bound_ppm=bound)
  c=dict(spec,gate=gate)
  try:
   correct,proved,fpp,hpp=a['correctness'](q,w,c,True)
   result=dict(correct=correct,certified=proved,fp_agree=fpp,hp_pass=hpp)
  except a['Invalid'] as e:result=dict(rejected=str(e))
  results[name]=dict(gate=gate,status=status,fp=fp,hp=hp,certificate=cert,bound=bound,returned=result)
 return results
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
