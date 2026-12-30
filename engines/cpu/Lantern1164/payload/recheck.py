"""Check all native observations and verify their registration against the captured bytes."""
import io,sys,json,zlib,hashlib,struct,csv
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stream import samples,parse,parse_row,check,sha,canonical,INPUTS,wire_input,MODES,read
import gate
PARENT='ba6317db41ec342248368bab658e6aa5cb6cd1e054fa41036996d5948771b34d'
def capture(path):
    build=json.loads((path/'build.json').read_bytes())
    buf=zlib.decompress((path/'capture.zlib').read_bytes())
    check(set(build['runs'])=={'O0','O3','ubsan'},'build set')
    check(build['inputs']==INPUTS and all(sha((HERE/n).read_bytes())==v for n,v in build['sources'].items()),'source identity')
    check(all(t['capture']==sha(buf) and t['size']==len(buf) for t in build['runs'].values()),'transcript')
    return io.BytesIO(buf),sha(canonical(build))
def seal(i,meta,build_id,wproof,row,line):
    ident=dict(fixture=i,wire=meta['wire_sha256'],query=meta['query_sha256'],stored=meta['stored_sha256'],
               source=build_id,mode=row['mode'],fallback=row['fallback'],contract='411-A1',tau='1/10',scale='1',route='full-primary',shape=[4,128,64])
    key=sha(canonical(ident))
    return sha(canonical([key,wproof,sha(line),sha(canonical(row))]))
def controls(raw,row,proof):
    tested=[]
    def reject(test,desc):
        try:test()
        except ValueError:tested.append(desc)
        else:raise ValueError('control did not fail '+desc)
    def changed(field,word,index=0):
        r={**row};w=bytearray.fromhex(r[field])
        w[index:index+8]=struct.pack('<d',word)
        r[field]=w.hex()
        return r
    for r,label in [(changed('z',0.),'false zero'),(changed('native',2.,504),'last native component'),
                    (changed('y',0.,0),'altered proxy'),(changed('budget',0.,8),'zero weight debit'),
                    (changed('budget',0.,40),'omitted pre-output charge'),(changed('budget',-1.,0),'negative debit'),
                    (changed('z',1.,504),'off-axis coordinate')]:
        reject(lambda:gate.verify(raw,r,proof),label)
    for p,label in [(proof[:-1],'missing token'),([(0,0,0)]+proof[1:],'false mass'),
                    ([(proof[0][0]+1,proof[0][1],proof[0][2])]+proof[1:],'wrong gap')]:
        reject(lambda:gate.verify(raw,row,p),label)
    return tested
def run(inputs,bundle):
    stream,build_id=capture(bundle)
    check(sha(wire_input(inputs))==json.loads((bundle/'build.json').read_bytes())['stdin_sha256'],'candidate input stream')
    counted=Counter();ledger=[];tests=[];distinct=set()
    for i,d,raw,_ in samples(inputs):
        proof,wproof=parse(stream,i,raw)
        for b in range(6):
            line=stream.readline();row=parse_row(line,b)
            check(gate.verify(raw,row,proof),'gate')
            claim=seal(i,d,build_id,wproof,row,line)
            if i==28 and b==0:
                tests=controls(raw,row,proof)
                for k,v in [('fallback',False),('mode','FP32')]:
                    check(seal(i,d,build_id,wproof,row|{k:v},line)!=claim,'binding control')
                    tests.append('binding '+k)
                check(seal(i+1,d,build_id,wproof,row,line)!=claim and seal(i,d,build_id,'',row,line)!=claim,'binding')
                tests+=['binding index','binding missing proof']
            counted['returned' if row['ok'] else 'refused']+=1
            distinct.add((d['stored_sha256'],row['mode'],row['fallback']))
            ledger.append([i,row['mode'],int(row['fallback']),int(row['ok']),claim])
    check(stream.read()==b'','trailing record')
    return ledger,dict(counts=counted,distinct_settings=len(distinct),controls=tests)
def compare(folder,inputs,out=None):
    ledger,stats=run(inputs,folder)
    blob=canonical(ledger)+b'\n'
    stats['ledger_sha256']=sha(blob)
    if out:
        with (out/'ledger.json').open('xb') as f:f.write(blob)
        with (out/'independent.json').open('xb') as f:f.write(canonical(stats)+b'\n')
    else:
        check((folder/'ledger.json').read_bytes()==blob,'sealed record mismatch')
        check((folder/'independent.json').read_bytes()==canonical(stats)+b'\n','summary')
    print(json.dumps(stats,sort_keys=True))
if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else None)
