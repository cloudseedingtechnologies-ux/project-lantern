"""Recreate physical stress witnesses and execute the frozen policy.
Use --make only for the developer's initial write in a clean directory.
"""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,platform
BASE=Path(__file__).resolve().parent
ROOT=BASE.parent
sys.path.insert(0,str(BASE))

def pins():
    sources={'scripts/desktop.py':'c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250',
        'scripts/geometry.py':'25ae6f047209ba224cdae8ae77bbcb73c48f3e4411ede88054ccfd4b23fd4a8a',
        'scripts/limbs.py':'78a2175a24437381415c8d88f20fa27e4bd1e249062571c1f799b5b3acc50f73',
        'scripts/wide.py':'71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99',
        'challenge2/blind.py':'ffe58233adcd533ee1d37bbb90558cec6f8c770f9ba7d927559c9fc16d34db63',
        'challenge3/blind.py':'9dae49950b1da94d21f285d40d9205eb4cb60ff55b5530a96ba83e465a061321'}
    for path,value in sources.items():
        if sha256((ROOT/path).read_bytes()).hexdigest()!=value:
            raise ValueError('source digest mismatch '+path)
    return sources

sources=pins()
import probe,extended,verify
from probe import wide
from verify import compact,ensure

def pack_request(r):
    w=wide.powers(r['t'],wide.provision())[1]
    c=(((w[0]<<1600)+w[1])<<1600)+w[2]
    status={k:r[k] for k in ('status','rule','sig','near','lo','hi','pen','z','image_sha256')}
    status['z']=list(status['z'])
    status['lo']=list(status['lo'])
    status['hi']=list(status['hi'])
    status['power1_hex']=hex(c)
    ensure(status['image_sha256']=='325e2362acf35fb863e34a118034660a2c423a140abe5c2fdd64fcd55ee766a0','ROM digest')
    word=2 if r['k']==136 else 1
    ensure(r['z']==(word,)*64,'proposal')
    return dict(k=r['k'],T=r['t'],orientation=r['sgn'],probe_word=word,key=r['key'],rows=r['rows'],policy=status)

def generate():
    for k in (122,123,125,127,128,129):
        for sign in (1,-1):
            yield pack_request(probe.deliver(k,sign))
    yield pack_request(probe.deliver(130,-1))
    yield pack_request(extended.extended())

def render(records):
    return (json.dumps(records,indent=2,sort_keys=True)+'\n').encode('ascii')

def main():
    records=list(generate())
    certs=[verify.verify(row) for row in records]
    ensure(len({r['key'] for r in certs})==len(certs),'distinct physical keys')
    data=b''.join(compact(r)+b'\n' for r in records)
    if sys.argv[1:]==['--make']:
        for path,raw in [('requests.jsonl.gz',gzip.compress(data,mtime=0)),('certificates.json',render(certs))]:
            with (BASE/path).open('xb') as out:
                out.write(raw)
    ensure(gzip.decompress((BASE/'requests.jsonl.gz').read_bytes())==data,'physical replay')
    ensure((BASE/'certificates.json').read_bytes()==render(certs),'integer certificates')
    print('k sign true reader rule slack_exp dyadic_cell policy_slab 5120 5121 tokens')
    def fmt(h):
        return ''.join('+' if x>0 else '-' for x in h)
    for c in certs:
        print(c['k'],c['orientation'],c['exact'],c['policy'],c['policy_rule'],c['relative_gap_pow2_open'],
              fmt(c['exact_cell_signs']),fmt(c['policy_slab_signs']),fmt(c['finer_cell_signs']['5120']),
              fmt(c['finer_cell_signs']['5121']),c['tokens'])
    print('Regenerated records and certificates match',len(certs),'Python',platform.python_version())
if __name__=='__main__':
    main()
