"""Read-only controls for Word60 and the fixed-slot construction."""
import itertools,json,runpy,struct
from pathlib import Path
here=Path(__file__).resolve().parent
C=runpy.run_path(str(here/'word60.py'))
L=runpy.run_path(str(here/'lower.py'))
pack=C['pack'];get=C['get'];unpack=C['unpack']
need=L['need']
def reject(f,*args):
    try:f(*args)
    except ValueError:return 1
    raise ValueError('expected a rejection')
def run():
    result={}
    n=0
    for i in range(4):
        for s in (0,32768):
            for w in range(0x3f81):
                words=[1,0x8001,0x3f00,0xbf00]
                words[i]=w|s
                item=('YES',tuple(words))
                code=C['_slot'](*item)
                need(code<1<<60 and C['_read'](code)==item,'lane')
                n+=1
    result['signed_yes_lane_tests']=n
    n=0
    for ws in itertools.product(tuple(k|s for k in range(11) for s in (0,32768)),repeat=4):
        item=('IMPOSSIBLE',ws)
        code=C['_slot'](*item)
        need(code<1<<60 and C['_read'](code)==item,'negative')
        n+=1
    result['syntactic_negative_roundtrips']=n
    items=[('YES',(0x3f00+j,0x8001,0xbf80,128)) if j%3==0 else
           ('IMPOSSIBLE',(j%11,0x800a,0,1)) if j%3==1 else ('HOLD',None)for j in range(32)]
    pkt=pack(items)
    need(len(pkt)==240 and unpack(pkt)==items,'whole')
    for i in range(32):
        expected=C['_slot'](*items[i])
        need(((int.from_bytes(pkt,'little')>>(60*i))&((1<<60)-1))==expected,'offset')
        need(get(pkt,i)==items[i],'read')
    result['aligned_and_halfbyte_reads']=32
    rejected=sum(reject(get,pkt,j)for j in (-1,32,False))
    rejected+=sum(reject(unpack,p)for p in [pkt[:-1],pkt+b' ',bytearray(pkt)])
    rejected+=sum(reject(pack,p)for p in [items[:-1],items*2])
    for bad in [(0x3ffe|1<<15),(0x3fff|1<<35),(0x3fff|11<<15),0x3f81,(0x3f81<<45)]:
        rejected+=reject(unpack,bad.to_bytes(240,'little'))
    for pair in [('HOLD',(0,0,0,0)),('YES',(65536,0,0,0)),('YES',(True,0,0,0)),
                 ('IMPOSSIBLE',(0,0,0,11)),('YES',(0x7fc1,0,0,0)),('NO',None)]:
        rejected+=reject(pack,[pair]*32)
    result['malformed_rejected']=rejected
    # Flipping a syntactically valid low bit can pass the format checks.
    changed=bytes([pkt[0]^1])+pkt[1:]
    need(unpack(changed)!=items,'external binding')
    result['valid_layout_alteration_requires_outer_binding']=True
    # BF16 binade boundary: check the upper adjacent gap throughout the normal range in scope.
    def u(w):return w if w<128 else (128+(w&127))<<((w>>7)-1)
    for w in range(0x3f81):
        gap=(u(w+1)-u(w))
        need(gap==1 if w<256 else gap*128<=u(w),'gap')
    result['binade_gap_tests']=0x3f81
    # Legal equality, next-worse BF16 proposal and true-zero control in units of 1/256.
    gate=lambda t,z:100*(t-z)**2<=t*t
    need(gate(160,176) and not gate(160,177) and gate(0,0) and not gate(0,1),'threshold')
    result['threshold_checks']=4
    # Fresh physical controls use the independently implemented oracle if co-packaged.
    return result

def oracle_controls(decide):
    count=0
    for row in json.loads((here/'lower.json').read_bytes())['examples']:
        w=tuple(int(a,16)for a in row['word_hex'])
        raw=L['physical'](w)
        for query in (1,-1):
            b=raw if query==1 else b''.join(struct.pack('<5h',-k,*v)for k,*v in struct.iter_unpack('<5h',raw))
            d=decide(b,query)
            need(d['words'].split()==row['word_hex'],'synthesis')
            need(d['verdict']==('YES' if any(x&32767 for x in w)else 'IMPOSSIBLE'),'decision')
            count+=1
    # Four midpoints. The closest even choices alternate below and above.
    raw=b''.join(struct.pack('<5h',0,64+(i<512),64+(i<1536),-64-(i<512),-64-(i<1536))for i in range(2048))
    zero=b''.join(struct.pack('<5h',k%2,*([1 if k<1024 else -1]*4))for k in range(2048))
    for q in list(range(-16,0))+list(range(1,17)):
        for b,exp in [(raw,'3f00 3f02 bf00 bf02'),(zero,'0000 0000 0000 0000')]:
            d=decide(b,q)
            need(d['verdict']=='YES'and d['words']==exp,'ties and exact cancellation')
            count+=1
    # Constant 10/16 against 11/16, then one BF16 step further.
    raw=struct.pack('<5h',0,80,0,0,0)*2048
    for w,status in [(0x3f30,'YES'),(0x3f31,'FAIL')]:
        d=decide(raw,1,(w,0,0,0))
        need(d['verdict']==status,'proposal gate')
        count+=1
    return count

if __name__=='__main__':
    r=run()
    print(json.dumps(r,indent=2,sort_keys=True))
