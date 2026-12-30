"""Independent exact checks of the default reference-router challenges.

A1 exact stored-value target, fixed input and nonnegative first coordinate.
All remaining coordinates are exactly zero in the oracle and these captures.
"""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import struct
import sys
import zlib
from fractions import Fraction as Q
from functools import cache

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_router import need, digest, row, vector, blob, MODES, PINS, VARIANTS, metadata, gate_checks

S=1<<1536
# If the first field is an integer, all V are e0 and the next field is the low-key
# perturbation. Otherwise only V_0 is nonzero, at the registered gap.
FIXTURES={
 'constant_shift':(2**26,Q(2)**-64,1),
 'positive_tail':(None,712,2**20),
 'constant_neutral':(0,Q(2)**-64,1),
 'constant_23':(2**23,Q(2)**-64,1),
 'constant_28':(2**28,Q(2)**-64,1),
 'constant_edge':(2**26,Q(2)**-56,1),
 'constant_threshold':(2**26,0,1),
 'uniform':(None,0,1),
 'unit_tail':(None,712,1),
 'true_zero':(None,712,0),
 'tail_704':(None,704,2**20),
 'tail_708':(None,708,2**20),
 'tail_708_half':(None,Q(1417,2),2**20),
 'tail_708_threequarters':(None,Q(2835,4),2**20),
 'tail_709':(None,709,2**20),
 'tail_720':(None,720,2**20),
 'tail_744':(None,744,2**20),
 'tail_768':(None,768,2**20)
}


@cache
def exp_negative(a):
    """Lower and upper bounds in units 2^-1536."""
    need(0<=a<=768,'series domain')
    x=Q(a)/1024
    acc=term=Q(1)
    for i in range(1,37):
        term=-(term*x)/i
        acc+=term
        if i==35:
            lower=acc
    l=lower*S//1
    u=-((-acc*S)//1)
    for _ in range(10):
        l=l*l//S
        u=-((-u*u)//S)
    need(0<l<=u<=S and (u-l)*(1<<120)<l,'positive narrow exponential')
    return l,u


def weight(a):
    l,h=exp_negative(a)
    return Q(l,131*S+l),Q(h,131*S+h)


def input_check(case,header,data):
    add,x,signal=FIXTURES[case]
    need(len(header)==6 and header[:5]==['I',case,'132','1','4'],'header')
    q=blob(header[5],256)
    if add is not None:
        expected_q=struct.pack('<fff',256.,2.**-56,float(add))+bytes(244)
        cold_key=row()[:4]+row(add)[:124]
        high=row(256)[:4]+cold_key[4:]
        low=row(0,x)[:4]+cold_key[4:]
        hot=high*2+low*2+row(1)*4
        cold_val=1
    else:
        a,b=(708,x-708) if x in (Q(1417,2),Q(2835,4),709) else (x,0)
        expected_q=struct.pack('<ff',1.,float(bool(b)))+bytes(248)
        hot=row(-a,-b)+row()*3+row(signal)+row()*3
        cold_key=row()
        cold_val=0
    need(q==expected_q and data[0]==hot,'hot bytes or query')
    h=data[1]
    need(len(h)==832 and len(data)==8 and zlib.crc32(h[:828])==int.from_bytes(h[828:],'little'),'page header CRC')
    need(tuple(map(zlib.crc32,data[2:]))==struct.unpack_from('<6I',h,2),'payload CRC')
    need(data[2]==(cold_key*128 if add else bytes(12352)),'cold keys')
    need(h[26:538]==struct.pack('<d',float(cold_val))+bytes(504),'cold mean')
    need(h[538:828]==struct.pack('<d',float(cold_val))+bytes(282),'lookup table, caps or padding')
    if cold_val:
        # top exponent 127, zero code 0x7807. Unit coordinate has code zero.
        planes=b''.join(((b'\x7f'+b'\xff'*7)*128 if (0x7807 >> b)&1 else bytes(1024)) for b in range(15,-1,-1))
        need(h[:2]==b'\x7f\xff' and b''.join(data[3:])==planes,'nonzero cold V words')
        need(list(map(len,data[3:]))==[4096,2048,2048,4096,4096],'nonzero V parts')
    else:
        need(h[:2]==bytes(2) and data[3:]==list(map(bytes,(4096,2048,2048,4096,0))),'zero cold V words')
    wire=digest(b''.join(struct.pack('<I',len(v))+v for v in [q,*data]))
    need(wire==PINS['defaults']['inputs'][case],'different one-page wire')
    return wire


def enclosure(c,r,l,u):
    if c-r<=l<=u<=c+r:
        return 'PASS'
    if c+r<l or c-r>u:
        return 'FAIL'
    return 'HOLD'


def compare(case,wire,t):
    add,x,signal=FIXTURES[case]
    need(len(t)==4 and t[0]=='W' and t[1] in ('0','1'),'weight API')
    c=vector(t[2],132)
    r=vector(t[3],132)
    need(min(c)>=0 and min(r)>=0,'weight domain')
    if add is not None:
        lower=upper=Q(1)
        weight_status='NOT APPLICABLE'
        case_info={'shift':str(add*add),'perturbation':str(Q(x,1<<56))}
    else:
        l,u=weight(x)
        lower,upper=l*signal,u*signal
        weight_status=enclosure(c[0],r[0],l,u)
        case_info={'gap':str(x),'amplitude':str(signal),'exp_units_2m1536':list(map(str,exp_negative(x)))}
    details=dict(case=case,wire_sha256=wire,first_weight_interval=weight_status,
                 first_weight_center=str(c[0]),first_weight_radius=str(r[0]),uniform_flag=t[1]=='1',
                 target_interval=list(map(str,(lower,upper))),positive=lower>0,
                 target_at_least_binary64_normal=lower>=Q(1,1<<1022),**case_info)
    return details,lower,upper


def read_output(t,name,l,u):
    need(len(t)==12 and t[0]=='R','capture layout')
    need(all(v in ('0','1','2','3') for v in t[1:9]),'noncanonical route field')
    mode,enabled,ok,status,*flags=map(int,t[1:9])
    need(mode in range(3) and enabled in (0,1) and ok in (0,1) and status in range(4),'route codes')
    need((status==3)==(ok==0) and flags==[int(i==status) for i in range(4)],'route counters')
    need(enabled or status in (0,3),'fallback policy mismatch')
    parts=vector(t[9],6)
    need(min(parts)>=0 and parts[5]>=sum(parts[:4]),'reported total misses a component')
    item=dict(case=name,mode=MODES[mode],selective=bool(enabled),reported_ok=bool(ok),status=status,
              route=['fast','tier1a','tier1b','refused'][status],
              budget=list(map(str,parts)),default_call=mode==0 and enabled==1,credit=False)
    if not ok:
        need(t[10:]==['-','-'],'refusal contains an output')
        return dict(item,result='DECLINE',pre_check='NOT APPLICABLE')
    h,z=vector(t[10],64),vector(t[11],64)
    need(not any(h[1:]) and not any(z[1:]),'unexpected tail components')
    if mode:
        delivered=blob(t[11],512)
        for v, in struct.iter_unpack('<d',delivered):
            word=struct.pack('<f',v)
            need(struct.unpack('<f',word)[0]==v and (mode==1 or word[:2]==bytes(2)),'format mismatch')
    observed=z[0]
    # For z >= 0 and y >= 0, relative error <= 0.1 iff 9y <= 10z <= 11y.
    if 9*u<=10*observed<=11*l:
        result='CORRECT ACCEPT'
    elif 10*observed<9*l or 10*observed>11*u:
        result='FALSE ACCEPT'
    else:
        result='UNRESOLVED'
    measured='undefined' if l==u==0 else '1' if observed==0 and l>0 else str(abs(observed-l)/l) if l==u else None
    return dict(item,result=result,pre_check=enclosure(h[0],parts[5],l,u),
                delivered=str(observed),proxy=str(h[0]),relative_error=measured,
                output_f64le_sha256=digest(blob(t[11],512)),**gate_checks(h,z,parts))


def examine(data):
    need(type(data) is bytes and len(data)<=4*1024*1024 and data.endswith(b'\n'),'size or framing')
    rows=[line.split(' ') for line in data.decode('ascii').splitlines()]
    i=0
    inputs={}
    measurements=[]
    for name in FIXTURES:
        need(i+16<=len(rows),'incomplete case')
        head=rows[i]
        i+=1
        packets=[]
        for j in range(8):
            f=rows[i]
            need(len(f)==4 and f[:2]==['P',str(j)],'packet order')
            need(f[2]==str(len(f[3])//2),'packet size')
            packets.append(blob(f[3],int(f[2])))
            i+=1
        wire=input_check(name,head,packets)
        inputs[name],lo,hi=compare(name,wire,rows[i])
        i+=1
        for mode in range(3):
            for fb in (1,0):
                need(rows[i][:3]==['R',str(mode),str(fb)],'result order')
                measurements.append(read_output(rows[i],name,lo,hi))
                i+=1
    need(i==len(rows),'extra cases')
    results=Counter(r['result'] for r in measurements)
    wrong=[r for r in measurements if r['result']=='FALSE ACCEPT']
    misses=sorted(k for k,v in inputs.items() if v['first_weight_interval']=='FAIL')
    gate_misses=sum(r.get('conditional_10pct') is False for r in measurements)
    output_misses=sum(r.get('output_diagnostic_covers') is False for r in measurements)
    pre_misses=sum(r['pre_check']=='FAIL' for r in measurements)
    return dict(inputs=inputs,rows=measurements,counts=dict(results),
                default_counts=dict(Counter(r['result'] for r in measurements if r['default_call'])),
                false_by_route=dict(Counter(r['route'] for r in wrong)),
                disabled_wrong=sum(not r['selective'] for r in wrong),
                wrong_cases=sorted({r['case'] for r in wrong}),first_weight_misses=misses,
                pre_misses=pre_misses,conditional_failures=gate_misses,output_diagnostic_misses=output_misses,
                status='FAIL' if wrong or misses or pre_misses or gate_misses or output_misses else 'HOLD',
                qualification='HOLD',historical_attestation=False)


def paired(folder):
    log=json.loads((folder/'native.json').read_bytes())
    metadata(log,'defaults','defaults.cpp')
    reports={}
    for which in VARIANTS:
        trials=[]
        for opt in ('O0','O3'):
            name=which+'-'+opt+'.txt'
            raw=(folder/name).read_bytes()
            need(digest(raw)==log['transcripts'][name],'transcript mismatch')
            trials.append(raw)
        need(trials[0]==trials[1],'optimization disagreement')
        reports[which]=examine(trials[0])
    need(reports['original']['inputs']==reports['isolated_change']['inputs'],'different packet or weight captures')
    return reports


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__,allow_abbrev=False)
    ap.add_argument('capture',type=Path)
    ap.add_argument('--sha256',help='independently held SHA-256, mandatory for a single file')
    ap.add_argument('--out',type=Path,help='new output JSON outside this package')
    ap.add_argument('--strict',action='store_true',help='exit 3 for any refuted bound or false acceptance')
    opts=ap.parse_args()
    if opts.capture.is_file():
        data=opts.capture.read_bytes()
        need(digest(data)==opts.sha256,'single candidate requires a matching digest')
        results={'candidate':examine(data)}
    else:
        need(opts.sha256 is None,'use directory capture inventory')
        results=paired(opts.capture)
    if opts.out:
        need(not opts.out.resolve().is_relative_to(HERE.parent),'choose output outside the package')
        with opts.out.open('x') as dst:
            json.dump(results,dst,sort_keys=True,indent=2)
            dst.write('\n')
    for key,item in results.items():
        print(key,item['status'],item['counts'],'wrong by path',item['false_by_route'])
    if opts.strict and any(r['status']=='FAIL' for r in results.values()):
        raise SystemExit(3)

