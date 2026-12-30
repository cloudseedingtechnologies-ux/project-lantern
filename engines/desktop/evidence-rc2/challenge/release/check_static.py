"""Read a pinned compiler image only as bytes. No executable loading or subprocesses.
python3 -IBS check_static.py EXTRACTED_RESUME_1 PROBE_407_DATA FRESH_OUTPUT
"""
import hashlib, json, struct, sys, zipfile
from pathlib import Path

D=1<<112
RC1='bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'
IMAGE='eb34bd71ec5be95c64962766d6c1c8f154f012fce29e2ed98c087e6bd4156975'
FUNCTIONS={
    'main': (0x1400,3665,'3fcea923f76fb1932df4ba8282a2ab9fa9cff4a646afc861e88bf659450a1a29'),
    'route_progressive_gate_v72': (0x31800,24573,'072d33f55f05364462d176d65bea51182b84650cefba38bebf1701b7877f0f63'),
    'run_tier1b_kulisch_q112_head_v72': (0x21080,9993,'2047ee4a547b6743e15f9d763f19a78c2f8085ef003803d17e69ae4afcbbfb6f')}
def sha(x): return hashlib.sha256(x).hexdigest()
def need(test,what):
    if not test: raise ValueError(what)

def function_map(b):
    """Bind named functions to slices using this build's ELF64 little-endian .symtab."""
    def read(fmt,pos):return struct.unpack_from('<'+fmt,b,pos)
    need(b[:6]==b'\x7fELF\x02\x01' and read('HH',16)==(3,62),'ELF format')
    at=read('Q',40)[0]
    width,count=read('HH',58)
    sections=[read('IIQQQQIIQQ',at+j*width) for j in range(count)]
    tab,=[s for s in sections if s[1]==2]  # SHT_SYMTAB
    names=sections[tab[6]]
    functions={}
    for pos in range(tab[4],tab[4]+tab[5],tab[9]):
        n,kind,_,index,va,size=read('IBBHQQ',pos)
        if (kind&15)!=2 or not size or not index: continue
        name=b[names[4]+n:].split(b'\0',1)[0].decode('ascii')
        for alias,(want,sz,h) in FUNCTIONS.items():
            if alias not in name or va!=want: continue
            sec=sections[index]
            off=sec[4]+va-sec[3]
            need(sec[2]&4 and off==want and size==sz and sha(b[off:off+size])==h,alias)
            functions[alias]={'address':hex(va),'size':size,'sha256':h}
    need(set(functions)==set(FUNCTIONS),'missing functions')
    return functions

def instruction_check(b):
    """Byte checks pin the interpretation in STATIC.md, not a general x86 decoder."""
    def match(pos,words):
        x=bytes.fromhex(words)
        need(b[pos:pos+len(x)]==x,hex(pos))
    edges=[]
    def edge(pos,words,end,n=4):
        match(pos,words)
        left=pos+len(bytes.fromhex(words))
        dst=left+n+int.from_bytes(b[left:left+n],'little',signed=True)
        need(dst==end,hex(pos))
        edges.append([hex(pos),hex(dst)])
    for p,fn in [(0x1978,0x31800),(0x205c,0x31800),(0x36133,0x21080),(0x1e8a,0x21080)]:
        edge(p,'e8',fn)
    # Max, huge and just below huge. The latter scaled gap is exactly 2^128-1.
    edge(0x21433,'0f84',0x21e70)
    edge(0x214ec,'0f84',0x22a05)
    edge(0x22aff,'0f82',0x23354)
    edge(0x23389,'0f85',0x23767)
    edge(0x2376b,'e9',0x232b8)
    edge(0x232bf,'eb',0x2325f,1)
    edge(0x23280,'e9',0x21515)
    need(int.from_bytes(b[0x38740:0x38750],'little')==D,'encoded one')
    bound=113*0xb17217f7d1cf79abc9e3b39803f3-1
    threshold=lambda x,y: (int.from_bytes(b[x:x+8],'little')+(int.from_bytes(b[y:y+8],'little')<<64))
    need(threshold(0x22ae1,0x22af4)==threshold(0x2336a,0x23374)==bound,'short circuit')
    # Low path. Zero shortcut plus the 112-step fraction division.
    edge(0x21654,'74',0x216c3,1)
    match(0x2166b,'b9 6f000000')
    edge(0x216b3,'73',0x21680,1)
    match(0x216bb,'4d0fac e8 01 49d1e9')
    # High numerator==denominator shortcut supplies both D and D/2.
    edge(0x2170e,'0f84',0x232c1)
    match(0x232c1,'48bb 0000000000800000 31c9 31f6 48bf 0000000000000100')
    edge(0x232d9,'e9',0x21798)
    # Long division. OR of both remainder halves, two MOVs, SETNE, then add with carry.
    match(0x2171c,'bd 6f000000')
    edge(0x2173f,'72',0x2176c,1)
    edge(0x2176f,'73',0x21730,1)
    match(0x21771,'4809d0 4c8b0424 4c8b4c2408 0f95c0 0fb6c0 4801c6 4883d700')
    match(0x2178a,'4889f1 4889fb 480facf901 48d1eb')
    # Midpoint uses half-sums plus the AND of low bits, before the same loop repeats.
    match(0x21798,'4c89e0 31d2 4821f0 83e001 4901c8 4911d9 4901c0 4911d1')
    edge(0x2267b,'0f85',0x21632)
    return edges

def division(a,b):
    """Integer model of the two reviewed quotient loops. No object code executes."""
    if a==b: q,r=D,0
    else:
        q,r=0,a
        for bit in range(111,-1,-1):
            r*=2
            if r>=b:
                r-=b
                q|=1<<bit
    need((q,r)==divmod(a*D,b),'quotient identity')
    increment=int(bool((r>>64)|(r&((1<<64)-1))))
    return {'num':a,'den':b,'quotient':q,'remainder':r,'increment_if_upper':increment}

def main(old,probe,out):
    p=old/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip'
    need(sha(p.read_bytes())==RC1,'rc1 pin')
    with zipfile.ZipFile(p) as z:
        capture=json.loads(z.read(p.stem+'/evidence/capture.json'))
    b=probe.read_bytes()
    need(len(b)==260448 and sha(b)==capture['executable_sha256']==IMAGE,'image pin')
    funs=function_map(b)
    edges=instruction_check(b)
    # Inexact controls give a nonzero remainder in only the low or only the high half.
    trials=[division(*v) for v in [(D,D),(1,D),(D,D+131),(1,D+131),(0,D+131)]]
    need([t['increment_if_upper'] for t in trials]==[0,0,1,1,0],'remainder tests')
    need(trials[2]['remainder']==131**2 and trials[3]['remainder']==D,'inexact controls')
    def center(low,high):
        a=low['quotient']
        c=high['quotient']+high['increment_if_upper']
        return (a>>1)+(c>>1)+(a&c&1)
    maximum=center(trials[2],trials[0])
    other=center(trials[4],trials[1])
    need((maximum,other)==(D-66,0),'center values')
    report={'mode':'pinned compiler bytes read as data, no execution',
        'rc1_sha256':RC1,'image_sha256':IMAGE,'bytes':len(b),'functions':funs,
        'checked_direct_edges':edges,'arithmetic_checks':trials,
        'maximum_center':maximum,'nonmaximum_center':other,'sum_numerator':maximum+131*other,
        'denominator':D,'distinct_from_one':maximum+131*other!=D,
        'limit':'Conditional on the archived capture binding. No dynamic trace or new execution.'}
    out.mkdir(mode=0o700)
    with (out/'static.json').open('x') as f:
        f.write(json.dumps(report,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
