"""Reconstruct the synthetic 407 input and assess each returned vector offline.

The fixed fixture oracle is independent of every router implementation and of
the reported budget. A candidate transcript never establishes historical custody.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys
import zlib

HERE=Path(__file__).resolve().parent
PIN='60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd'
MODES=['FP64','FP32','BF16']
LARGE=1<<65
SMALL=Q(1,1<<48)
# n, pages, exponent, signal, balanced pair amplitude, translated keys
REGISTER={
 'near_pair':(544,4,120,1,LARGE,False),
 'near_constant':(544,4,120,1,0,False),
 'near_unit_pair':(544,4,120,SMALL,1,False),
 'near_translated':(544,4,120,1,LARGE,True),
 'near_one_page':(132,1,120,SMALL,1,True),
 'first_carry':(544,4,113,1,LARGE,False),
 'last_exact':(544,4,112,1,LARGE,False),
 'at_threshold':(544,4,0,1,LARGE,False),
 'divider_constant':(32804,256,-1,1,0,False),
 'divider_pair':(32804,256,-1,1,LARGE,False),
 'sum_constant':(65537,511,-2,1,0,False),
 'sum_pair':(65537,511,-2,1,LARGE,False),
}
VARIANTS=('original','isolated_change')
PINS=json.loads((HERE/'wire.json').read_bytes())


def need(ok,why):
    if not ok:
        raise ValueError(why)


def digest(x):
    return sha256(x).hexdigest()


def blob(text,n):
    need(len(text)==2*n and 0<=n<=65536,'unexpected byte extent')
    b=bytes.fromhex(text)
    need(b.hex()==text,'noncanonical hex')
    return b


def vector(raw,n):
    data=struct.unpack('<'+str(n)+'d',blob(raw,8*n))
    need(all(map(math.isfinite,data)),'nonfinite data')
    return tuple(map(Q,data))


def gate_checks(h,z,budget):
    """Test the output diagnostic and the *conditional* scale-free criterion.

    sqrt(A) + M <= sqrt(B) iff B-A-M^2 >= 0 and (B-A-M^2)^2 >= 4 A M^2.
    This says nothing about the truth of the producer's pre-output premise.
    """
    delta=sum((x-y)**2 for x,y in zip(h,z,strict=True))
    a=sum((99*x-100*y)**2 for x,y in zip(h,z,strict=True))
    m=99*budget[5]
    d=100*sum(y*y for y in z)-a-m*m
    return dict(output_error2=str(delta),output_diagnostic_covers=delta<=budget[4]**2,
                conditional_10pct=d>=0 and d*d>=4*a*m*m)


def metadata(log,kind,source):
    expected=PINS[kind]
    need(log['archive']==PIN and log['driver']==digest((HERE/source).read_bytes())==expected['driver']
         and log['headers']==PINS['headers'] and log['transcripts']==expected['transcripts']
         and log['optimization_agrees'] is True and log['run']==['./router','grid']
         and log['experimental_407']=='df86b55d7cfa3b1d0fa15f6d94dd5ceadf3410e55cd5c4a85459be50c894264c',
         'capture identity')


def row(x=0,y=0):
    """Each scalar must have an exact normal BF16 encoding, or be zero."""
    tokens=[]
    for t in (x,y):
        f=struct.pack('<f',float(t))
        need(f[:2]==b'\0\0' and struct.unpack('<f',f)[0]==t,'inexact BF16 word')
        tokens.append(f[2:])
    return b''.join(tokens)+bytes(124)


def verify_packets(case,header,packets):
    n,p,k,signal,m,translated=REGISTER[case]
    need(header[:5]==['I',case,str(n),str(p),'4'] and len(header)==6,'input metadata')
    q=blob(header[5],256)
    second=Q(1,1<<56) if k>=0 else 0
    need(q==struct.pack('<ff',256. if k>=0 else 1.,float(second))+bytes(248),'query')
    hot=n-128*p
    k0=row(256 if translated else 0)
    rest=row(-256 if k>=0 and not translated else 0)
    if k>=0:
        delta=Q(2)**(56-k) if k else 0
        k2=k3=row(0 if translated else -256,delta)
    else:
        k2=row(-1 if k==-1 else -Q(1,1<<120))
        k3=rest
    want_k=k0*2+k2+k3+rest*(hot-4)
    want_v=row(signal,m)+row(signal,-m)+row(signal)*(hot-2)
    need(len(packets)==8+int(p==4),'wrong packet roster')
    need(packets[0]==want_k+want_v,'hot input bytes')
    meta,key=packets[1:3]
    need(len(meta)==832 and zlib.crc32(meta[:828])==int.from_bytes(meta[828:],'little'),'metadata CRC')
    need(tuple(map(zlib.crc32,packets[2:8]))==struct.unpack_from('<6I',meta,2),'layer CRC')
    # The all-zero key page has an all-zero 12-bit form. Other keys use raw BF16.
    need(key==(bytes(12352) if rest==bytes(128) else rest*128),'cold keys')
    top=127 if signal==1 else 79
    need(meta[:2]==bytes([top,255]),'value exponent and exceptions')
    need(meta[26:538]==struct.pack('<d',float(signal))+bytes(504),'stored cold mean')
    need(meta[538:828]==struct.pack('<d',float(signal))+bytes(282),'lookup table, caps or padding')
    # Row encoding on these pages is one unit-mantissa value, then 63 zeros.
    # Zero has exponent delta top. Plane bits pack the first column at the MSB.
    zero_code=((top&7)<<12)|((top&8)<<8)|(top>>4)
    one_row=b'\x7f'+b'\xff'*7
    layers=b''.join(one_row*128 if zero_code&(1<<bit) else bytes(1024) for bit in range(15,-1,-1))
    need([len(b) for b in packets[3:8]]==[4096,2048,2048,4096,4096] and
         b''.join(packets[3:8])==layers,'cold values')
    need(p!=4 or len(packets[8])==174,'unexpected trailer size')
    # Include lengths and all repeated pages in the digest. The C++ emitter
    # compared the raw pages before representing them with one repeated tuple.
    def tagged(data):
        return struct.pack('<I',len(data))+data
    h=sha256(tagged(q)+tagged(packets[0]))
    one=b''.join(map(tagged,packets[1:8]))
    for _ in range(p):
        h.update(one)
    if p==4:
        h.update(tagged(packets[8]))
    need(h.hexdigest()==PINS['routes']['inputs'][case],'expanded wire differs from registered fixture')
    return dict(case=case,tokens=n,pages=p,hot=hot,scaled_query_sha256=digest(q),
        signal=str(signal),amplitude=str(m),expanded_wire_sha256=h.hexdigest(),
        cold_page_sha256=digest(one),repeated_cold_pages=p,expected_1st=str(signal),
        paired_equal_keys=want_k[:128]==want_k[128:256],
        scope='query, exact hot and identical cold K/V words, stored mean, part lengths and CRC')


def analyze(case,fields):
    n,p,k,s,m,translated=REGISTER[case]
    need(len(fields)==12 and fields[0]=='R','wrong result layout')
    need(all(v in ('0','1','2','3') for v in fields[1:9]),'noncanonical route field')
    mode,enabled,ok,status,*counters=map(int,fields[1:9])
    need(mode in range(3) and enabled in (0,1) and ok in (0,1) and status in range(4),'result enums')
    need((status==3)==(ok==0) and counters==[int(i==status) for i in range(4)],'inconsistent route counters')
    need(enabled or status in (0,3),'fallback active with policy off')
    terms=vector(fields[9],6)
    need(min(terms)>=0 and terms[5]>=sum(terms[:4]),'budget undercounts terms')
    row=dict(case=case,mode=MODES[mode],fallback=bool(enabled),reported_ok=bool(ok),status=status,
             route=['fast','tier1a','tier1b','refused'][status],target=str(s),total_pre_ceiling=str(terms[-1]),
             debits=list(map(str,terms[:5])),credit=False)
    if not ok:
        need(fields[-2:]==['-','-'],'denied output must be absent')
        return dict(row,result='DECLINE',ceiling_contains_error=None)
    h,z=vector(fields[10],64),vector(fields[11],64)
    stored=blob(fields[11],512)
    for (word,) in struct.iter_unpack('<d',stored):
        if mode:
            single=struct.pack('<f',word)
            need(struct.unpack('<f',single)[0]==word and (mode==1 or single[:2]==bytes(2)),
                 'claimed format cannot represent returned word')
    # K_0 == K_1, so the only two nonconstant contributions cancel.
    # This remains true for any common finite logit scale and every normalization.
    def error2(x):
        return (x[0]-s)**2+sum(v*v for v in x[1:])
    delivered,pre=error2(z),error2(h)
    covers=pre<=terms[-1]**2
    within=100*delivered<=s*s
    return dict(row,result='CORRECT ACCEPT' if within else 'FALSE ACCEPT',ceiling_contains_error=covers,
                proxy_first=str(h[0]),returned_first=str(z[0]),tail_zero=not any(z[1:]),
                pre_error2=str(pre),delivered_error2=str(delivered),
                relative_error2=str(delivered/(s*s)),first_ratio=str(z[0]/s),output_f64le_sha256=digest(stored),
                **gate_checks(h,z,terms))


def examine(data):
    need(type(data) is bytes and len(data)<=4*1024*1024 and data.endswith(b'\n'),'capture size or framing')
    fields=[line.split(' ') for line in data.decode('ascii').splitlines()]
    i=0
    fixtures={}
    results=[]
    for case,(_,pages,*_) in REGISTER.items():
        need(i<len(fields),'missing fixture')
        header=fields[i]
        i+=1
        packets=[]
        for j in range(8+int(pages==4)):
            need(i<len(fields) and len(fields[i])==4 and fields[i][:2]==['P',str(j)],'missing packet')
            need(fields[i][2]==str(len(fields[i][3])//2),'packet size')
            packets.append(blob(fields[i][3],int(fields[i][2])))
            i+=1
        fixtures[case]=verify_packets(case,header,packets)
        for mode in range(3):
            for flag in (1,0):
                need(i<len(fields) and fields[i][:3]==['R',str(mode),str(flag)],'missing or reordered result')
                results.append(analyze(case,fields[i]))
                i+=1
    need(i==len(fields),'extra records')
    counts=Counter(r['result'] for r in results)
    accepted_bad_bounds=[r for r in results if r['ceiling_contains_error'] is False]
    gate_misses=sum(r.get('conditional_10pct') is False for r in results)
    output_misses=sum(r.get('output_diagnostic_covers') is False for r in results)
    return dict(inputs=fixtures,rows=results,counts=dict(counts),
          enabled=dict(Counter(r['result'] for r in results if r['fallback'])),
          disabled=dict(Counter(r['result'] for r in results if not r['fallback'])),
          insufficient_pre_ceilings=len(accepted_bad_bounds),
          conditional_failures=gate_misses,output_diagnostic_misses=output_misses,
          wrong_cases=sorted({r['case'] for r in results if r['result']=='FALSE ACCEPT'}),
          status='FAIL' if accepted_bad_bounds or counts['FALSE ACCEPT'] or gate_misses or output_misses else 'HOLD',
          historical_attestation=False,qualification='HOLD')


def paired(folder):
    log=json.loads((folder/'native.json').read_bytes())
    metadata(log,'routes','router.cpp')
    result={}
    for which in VARIANTS:
        transcripts=[]
        for opt in ('O0','O3'):
            key=f'{which}-{opt}.txt'
            raw=(folder/key).read_bytes()
            need(digest(raw)==log['transcripts'][key],'capture digest')
            transcripts.append(raw)
        need(transcripts[0]==transcripts[1],'optimization-dependent result')
        result[which]=examine(transcripts[0])
    need(result['original']['inputs']==result['isolated_change']['inputs'],'wire mismatch across implementations')
    return result


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__,allow_abbrev=False)
    ap.add_argument('capture',type=Path,help='directory with four pinned captures or a single grid file')
    ap.add_argument('--sha256',help='independently held digest for a single grid file')
    ap.add_argument('--out',type=Path,help='new JSON file, external to this package')
    ap.add_argument('--strict',action='store_true',help='exit 3 for wrong accepted output or understated pre-ceiling')
    opt=ap.parse_args()
    if opt.capture.is_file():
        need(opt.sha256 is not None,'a single candidate requires a detached digest')
        raw=opt.capture.read_bytes()
        need(digest(raw)==opt.sha256,'captured bytes changed')
        observations={'candidate':examine(raw)}
    else:
        need(opt.sha256 is None,'use the directory capture inventory')
        observations=paired(opt.capture)
    if opt.out is not None:
        need(not opt.out.resolve().is_relative_to(HERE.parent),'choose output outside the package')
        with opt.out.open('x') as f:
            json.dump(observations,f,sort_keys=True,indent=2)
            f.write('\n')
    for name,v in observations.items():
        print(name,v['status'],v['counts'],'understated ceilings',v['insufficient_pre_ceilings'])
    if opt.strict and any(v['status']=='FAIL' for v in observations.values()):
        raise SystemExit(3)

