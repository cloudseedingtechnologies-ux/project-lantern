"""Independent implementation of the example commitments and supplied physical record."""
import hashlib,struct,json
from fractions import Fraction as F
from pathlib import Path
P=Path('pinned-intake')
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def require(t,reason):
    if not t:raise ValueError(reason)
def nocollisions(items):
    require(len(items)==len(dict(items)),'duplicate key')
    return dict(items)
def J(x):return json.dumps(x,ensure_ascii=True,separators=(',',':'),sort_keys=True).encode()
def un(b):
    x=json.loads(b,object_pairs_hook=nocollisions)
    require(J(x)==b,'noncanonical JSON')
    return x
def tag(t,d):return sha(b'lantern/rc2/'+t.encode()+b'\n'+J(d)+b'\n')
def le(hex,t):
    b=bytes.fromhex(hex);require(hex==b.hex() and len(b)==8*t,'FP64 length')
    return list(map(F,struct.unpack('<'+str(t)+'d',b)))
def table(p):return [un(l) for l in (P/'sample'/p).read_bytes().splitlines()]
def main():
    f=json.loads((P/'FREEZE.json').read_bytes());e=(P/'examples.json').read_bytes()
    require(sha(e)==f['samples'] and e.endswith(b'\n') and sha((P/'INTAKE.md').read_bytes())==f['contract'],'pins')
    a=un(e[:-1])
    require(a['bundle']['name']=='synthetic-control' and table('bundle.json')==[a['bundle']],'sample label')
    for k in ('source','adapter','build','policy'):
        require(sha((P/'sample'/(k+'.bin')).read_bytes())==a['bundle'][k],'synthetic part')
    for k in ('inputs','observations','anchors'):require(table(k+'.jsonl')==a[k],k)
    require([(J(q)).decode() for q in table('traces.jsonl')]==a['traces'],'trace')
    require(len(a['inputs'])==1 and len(a['observations'])==len(a['anchors'])==len(a['traces'])==2,'counts')
    s=a['inputs'][0];require((s['index'],s['codec'])==(28,'kv8'),'sample fixture')
    stream=Path('verified/grid/payload/inputs.dat').read_bytes()
    require(sha(stream)=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167','builder pin')
    raw=stream[4+28*33920:4+29*33920];parts=[bytes.fromhex(x) for x in s['parts']]
    query=b''.join(bytes(2)+raw[i:i+2] for i in range(0,128,2))
    require(query.hex()==s['query'] and len(parts)==8 and raw[128:]==b''.join(parts),'decoded words')
    frames=[[i,len(p),sha(p)] for i,p in enumerate(parts)]
    wire=sha(b''.join(struct.pack('<I',len(p))+p for p in parts))
    for i,(r,t,z) in enumerate(zip(a['observations'],a['traces'],a['anchors'],strict=True)):
        q=r['req'];v=r['answer'];w=r['witness']
        expected=dict(v=2,suite='411-A1-64x132-4-128-1-1/10',index=28,stored=sha(raw),query=sha(query),codec='kv8',packets=frames,wire=wire,format='FP64',fallback=(i==0),candidate=a['bundle'])
        require(J(q)==J(expected),'request settings')
        k=tag('request',q);body=tag('answer',dict(k=k,answer=v))
        require(k==r['k']==w['request'] and body==r['body']==w['response'],'pair')
        require(w['kind']=='synthetic-control' and w['trace']==r['external']==sha(t.encode()) and un(t.encode())==dict(k=k,body=body,observed=v),'trace bind')
        require(r['evidence']==tag('witness',dict(k=k,body=body,witness=w)) and z=={n:r[n] for n in ('k','body','evidence','external')},'witness bind')
        if i:
            require(v['status']=='REFUSED' and all(v[q] is None for q in ['nominal','final','round']),'refusal')
        else:
            require(f['request']==k and f['answer']==body and v['status']=='RETURNED','frozen example')
            y=le(v['nominal'],64);last=le(v['final'],64)
            charge=le(v['budget']['output'],1)[0]
            require(y==[1]+[0]*63 and last==[F(31,32)]+[0]*63 and v['round']==dict(factor='31/32',kind='exact',pre=None),'64-coordinate example')
            require(charge==F(1,32) and sum((u-v)**2 for u,v in zip(y,last))==charge**2 and 10*abs(last[0]-1)<=1,'post-shrink charge')
    return dict(scope='Original synthetic example only. It supplies two FP64 observations and leaves four settings missing.',source_sha256=sha(e),request=f['request'],answer=f['answer'],stored_sha256=sha(raw),query_sha256=sha(query),observed_kv8_wire=wire,
        returned=1,refused=1,missing=4,word_count_per_vector=64,output_charge='1/32',canonical_binding='PASS',sample_files_manifest_sha256=sha((P/'sample/SHA256SUMS').read_bytes()),historical_freeze_manifest_label=f['manifest'],note='The earlier in-memory manifest field has no identified byte object in this package. It is preserved verbatim. Verify the materialized sample with its own SHA256SUMS and the new publication inventory.')
if __name__=='__main__':print(json.dumps(main(),indent=2))
