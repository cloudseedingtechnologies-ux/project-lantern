"""Exact numerical receiver for the 56 uniform-attention CPU regressions only.
No imports from the auditor or drivers. Supports standard-library Python 3.12+.
Recomputes each verdict from typed bytes and the specified 10% L2 contract.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,math,struct,sys
shape='uniform/1|Q:1x64|K,V:544x64|KVQ:f32le|out:1x64:f64le|L2:1/10|zero:exact'
def need(c,why):
 if not c:raise ValueError(why)
def sha(b):return sha256(b).hexdigest()
def canonical(k):return json.dumps(k,separators=(',',':')).encode('ascii')
def expected():
 for scale,swap in product(['1','1/'+str(1<<65)],[0,1]):
  for trailer,fmt in product([0,2],range(3)):
   yield ['carbon',scale,swap,trailer,fmt]
  for hot,dispatch,family in product([0,1],[0,64],['cobalt','dense']):
   yield [family,scale,swap,hot,dispatch]
def generate(scale,swap):
 # Independent creation of raw K, V and Q. All binary32 inputs fit BF16.
 s=F(scale)
 values=[(1<<65)*s,544*s,-(1<<65)*s]
 if swap:values=[values[i] for i in [0,2,1]]
 return bytes(544*64*4)+b''.join(struct.pack('<f',x)*64 for x in values)+bytes((541+1)*64*4)
def exact(data):
 n=544*64*4
 need(len(data)==2*n+64*4 and not any(data[:n]) and not any(data[2*n:]),'zero logits required')
 v=struct.unpack('<34816f',data[n:2*n])
 need(all(math.isfinite(x) for x in v),'finite values only')
 return tuple(sum((F(x) for x in v[j::64]),F(0))/544 for j in range(64))
def evaluate(target,raw):
 need(len(raw)==512,'incomplete output')
 z=struct.unpack('<64d',raw)
 need(all(math.isfinite(x) for x in z),'non-finite')
 n2=sum(y*y for y in target);e2=sum((F(a)-b)**2 for a,b in zip(z,target,strict=True))
 return dict(target_norm2=str(n2),error_norm2=str(e2),margin_times_100=str(100*e2-n2),verdict='within' if 100*e2<=n2 else 'outside')
def verify(folder):
 targets={};result=[];counts=Counter()
 expected_keys={canonical(k) for k in expected()}
 rows=(folder/'capture.jsonl').read_bytes().splitlines()
 need(len(rows)==len(expected_keys)==56,'row count')
 for line in rows:
  rec=json.loads(line)
  need(set(rec)=={'key','kvq','response'},'record fields')
  key,opaque=rec['key'],rec['response']
  need(canonical(key) in expected_keys,'unplanned or duplicate condition')
  expected_keys.remove(canonical(key))
  data=generate(key[1],key[2]);inp=sha(data)
  need(rec['kvq']==inp,'incorrect input for condition')
  if inp not in targets:
   entered=(folder/(inp+'.kvq')).read_bytes()
   need(entered==data,'captured input disagrees')
   targets[inp]=exact(entered)
  ref=targets[inp];need(all(y==F(key[1]) for y in ref),'exact oracle mismatch')
  if opaque is not None:
   raw=bytes.fromhex(opaque)
   need(opaque==raw.hex(),'noncanonical encoding')
   ev=evaluate(ref,raw)
  else:
   raw=b'';ev=dict(verdict='declined')
  statement=dict(contract=shape,condition=key,input_sha256=inp,response_sha256=sha(raw) if raw else None,**ev)
  counts[key[0]+'_'+ev['verdict']]+=1
  result.append({**statement,'statement_sha256':sha(canonical(statement))})
 need(not expected_keys and len(targets)==4,'inventory')
 return dict(regression_only=True,counts=dict(counts),proofs=result)
def controls():
 # An exact zero target and adjacent dyadic results on both sides of an
 # exact 10 percent boundary. No claim flags are input to evaluate().
 for y,z,verdict in [(0,0,'within'),(0,2**-1074,'outside'),(10,9,'within'),
                     (10,11,'within'),(10,math.nextafter(11,12),'outside'),(1,0,'outside')]:
  need(evaluate([F(y)]*64,struct.pack('<64d',*([z]*64)))['verdict']==verdict,'boundary')
 for data in [b'',bytes(511),struct.pack('<d',float('nan'))+bytes(504)]:
  try:evaluate([F(0)]*64,data)
  except ValueError:continue
  raise ValueError('bad evidence passed')
if __name__=='__main__':
 controls()
 report=verify(Path(sys.argv[1]))
 print(json.dumps(report,indent=2,sort_keys=True))
