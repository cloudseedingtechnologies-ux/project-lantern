"""Post-draw stripe sign relations. Only the source packet and a public precision bank enter setup."""
from pathlib import Path
import sys,hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'horizon13'))
def need(t,msg):
    if not t:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
PINS={
 'horizon13/shore.py':'be5b198d25917fe2b467f352976bb8b22f6f2fb2177d58e779154ea1beb0e46e',
 'horizon13/ripple.py':'7730831e9acd160d0b9e4f416c4c61cc41fb63e49715173a3fc5687a5d45e266',
 'horizon13/beam.py':'b26d1589adbcd69ec1e19d9899bb09d4b45592426e0aec2550678fe7c7dbb612',
 'horizon13/wave64.py':'b5e285c565bf945360b36bc2c7ade1bd5378f194c56ca5496c0e2a9b678e91c2',
 'meridian12/sign12.py':'c4299f703fbd97c99ef893313228b86fe141c0dc498ac49be774c43902888124',
 'meridian12/arc.py':'72f865f7f38865609ac1562f41f487de80a0b75a67f76111514293c5bf837cdc',
 'horizon_fix/compact.py':'6321d3a7a2b83255656decdaa2b7b9b1d4da0d32c85708c5fe5f22c9c8e6975a',
 'horizon_fix/scatter.py':'5dee7f60bf9ead45b5e8fd682d526a0ce527be88d803258ca5e4cefa97c7a2be',
 'demand6/charge_gate.py':'adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66'}
for path,h in PINS.items():need(sha((ROOT/path).read_bytes())==h,'source '+path)
import shore,ripple
BANKS={'Shore':(shore,8,'Horizon131'),'Ripple':(ripple,6,'Ripple131')}
ck=shore.ck
SLOPES=range(-15,16)
SIDES=(-1,1)
UNKNOWN=2
LIMIT=1400000
def anchor(op,t):
    # Nearest representable midpoint among odd 9-bit significands times 2^e,
    # e=0..9, and zero. The highest nonzero choice is below 2^18.
    x=op('abs',t)
    if op('LtE',x,128):return 0,0,0
    e=op('max',0,op('Sub',op('bit_length',x),9))
    if op('Gt',e,9):e=9
    odd=op('Add',op('LShift',op('RShift',x,op('Add',e,1)),1),1)
    if op('Gt',odd,511):odd=511
    if op('Lt',odd,257):odd=257
    m=op('LShift',odd,e)
    if op('Gt',e,0):
        prev=op('LShift',511,op('Sub',e,1))
        if op('Lt',op('abs',op('Sub',x,prev)),op('abs',op('Sub',x,m))):
            e=op('Sub',e,1);m=prev;odd=511
    if op('Lt',t,0):m=op('USub',m);odd=op('USub',odd)
    return m,odd,e

def axis(m,sites,fixed):
    op=m.op
    seen=[[op('Add',0,0)for _ in range(257)]for _ in range(2)]
    dim=[0,0];sums=[0]*4
    for x,y,c in sites():
        for j,z in enumerate((x,y)):
            i=op('Add',128,z)
            if op('Eq',seen[j][i],0):
                seen[j][i]=op('Add',0,1);dim[j]=op('Add',dim[j],1)
        for j,v in enumerate(c[1:]):sums[j]=op('Add',sums[j],v)
    swap=op('Lt',dim[1],dim[0])
    need(op('LtE',dim[int(swap)],8),'stripe axis')
    anchors={j:anchor(op,t)for j,t in enumerate(sums)if not(fixed&(1<<j))}
    return swap,dim,sums,anchors

def residual(op,z,c,A):
    v=op('LShift',z,11)
    # Zero anchor is a different structural format.
    return v if A==0 else op('Sub',v,op('Mult',A,c))

def collapse(m,sites,beam,k,rom,swap,anchors):
    # Build the two signed stripe transforms. No query data enter this pass.
    op=m.op;offset=(1<<k)+(1<<(11-k));mask=(1<<k)-1
    tmp={};axes=list(anchors)
    for x,y,v in sites():
        if swap:x,y=y,x
        h=[residual(op,v[j+1],v[0],anchors[j][0]) for j in axes]
        for b,t in ((-1,op('USub',y)),(1,y)):
            g=op('RShift',t,k)
            i=op('BitAnd',t,mask)
            u,w=rom.get(i)
            key=(x,b,g)
            if op('Eq',int(key in tmp),0):
                tmp[key]=[[op('Add',0,0),op('Add',0,0)]for _ in axes]
            for p,r in zip(tmp[key],h):
                p[0]=op('Add',p[0],op('Mult',u,r))
                p[1]=op('Add',p[1],op('Mult',w,r))
    grouped={}
    for (x,b,g),arr in tmp.items():
        if op('Eq',int(x in grouped),0):
            grouped[x]={(q,j):op('Add',0,0)for q in SIDES for j in axes}
        z=rom.get(g+offset)
        for j,p in zip(axes,arr):
            v=beam.mul(op,*p,*z)
            grouped[x][b,j]=op('Add',grouped[x][b,j],v)
    return grouped,len(tmp)

def contacts(m,beam,k,rom,col,anchors,notes):
    op=m.op
    margin=op('LShift',1,39)
    inner=op('LShift',1,33)
    items=[(b,j)for b in SIDES for j in anchors]
    result={t:[]for t in items}
    mixed=[]
    for key in items:
        if all(op('Gt',r[key],inner)for r in col.values()):result[key]=[1]*31
        elif all(op('Lt',r[key],op('USub',inner))for r in col.values()):result[key]=[-1]*31
        else:mixed.append(key)
    notes['constant_sign_rows']=len(items)-len(mixed)
    if not mixed:return result
    offset=(1<<k)+(1<<(11-k))
    parts={x:[beam.split(op,row[key])for key in mixed]for x,row in col.items()}
    negative=op('USub',margin)
    for a in SLOPES:
        accum=[op('Add',0,0)for _ in mixed]
        for x,rows in parts.items():
            s=op('Mult',a,x)
            g=op('RShift',s,k);i=op('BitAnd',s,(1<<k)-1)
            factor=beam.mul(op,*rom.get(i),*rom.get(g+offset))
            w=beam.split(op,factor)
            for l,p in enumerate(rows):
                accum[l]=op('Add',accum[l],beam.mul(op,*p,*w))
        for key,z in zip(mixed,accum):
            result[key].append(1 if op('Gt',z,margin)else -1 if op('Lt',z,negative)else UNKNOWN)
    return result

def exact_ties(m,sites,swap,anchors,status,notes):
    # Only a complete coefficient identity can yield an exact tie.
    op=m.op
    trials=matches=visits=0
    for b in SIDES:
        for k,a in enumerate(SLOPES):
            lanes=[j for j in anchors if op('Eq',status[b,j][k],UNKNOWN)]
            if not lanes:continue
            trials+=len(lanes);visits+=1
            rows={}
            for x,y,v in sites():
                if swap:x,y=y,x
                s=op('Add'if b==1 else 'Sub',op('Mult',a,x),y)
                if op('Eq',int(s in rows),0):rows[s]=[op('Add',0,0)for _ in lanes]
                row=rows[s]
                for l,j in enumerate(lanes):
                    r=residual(op,v[j+1],v[0],anchors[j][0])
                    row[l]=op('Add',row[l],r)
            for l,j in enumerate(lanes):
                if all(op('Eq',v[l],0)for v in rows.values()):
                    status[b,j][k]=0;matches+=1
    notes.update(exact_scans=visits,exact_trials=trials,identities=matches,unresolved=trials-matches)

def encode(m,swap,anchors,status,capacity,notes):
    # Sorted discrete transitions at ticks of a. No interpolation across a cut.
    op=m.op;buf=bytearray([0x40|(int(swap)<<4)])
    kept=[];omitted=[]
    for j,(_,odd,e)in anchors.items():
        row=bytearray(((odd&1023)|(e<<10)).to_bytes(2,'little'))
        for b in SIDES:
            states=status[b,j];changes=[]
            for i in range(1,31):
                v=states[i]
                if op('NotEq',v,states[i-1]):changes.append(i|((v&3)<<5))
            row.append(len(changes)|((states[0]&3)<<5))
            row.extend(changes)
        # Pay for relation field writes on both success and failed packing.
        for c in row:op('Add',0,c)
        if op('LtE',op('Add',len(buf),len(row)),capacity):
            kept.append(j);buf[0]|=1<<j;buf.extend(row)
        else:omitted.append(j)
    op('Add',0,buf[0])
    notes.update(kept=kept,omitted=omitted)
    return bytes(buf)if kept else b''

def data_end(p):
    # Field offsets and bit extraction are structural in the inherited meter.
    return 32+6*(p[7]>>3)+(sum((54+5*t)*int.from_bytes(p[8+2*t:10+2*t],'little')for t in range(12))+7)//8
def decode(s):
    start=data_end(s.packet)
    if start==s.used:return False,{}
    p=s.packet[start:s.used]
    need(0<len(p)<=96-6*(s.packet[7]>>3)and p[0]&224==64,'header')
    swap=bool(p[0]&16)
    def code(x):return -1 if x==3 else x
    out={};i=1
    for j in range(4):
        if p[0]&(1<<j):
            z=int.from_bytes(p[i:i+2],'little');i+=2
            odd=ck.old.signed(z&1023,10);e=(z>>10)&15
            rows={}
            for b in SIDES:
                v=p[i];i+=1;t=v&31
                first=code((v>>5)&3)
                rows[b]=(first,tuple((c&31,code((c>>5)&3))for c in p[i:i+t]))
                i+=t
            out[j]=(odd,e,rows)
    need(i==len(p),'length')
    return swap,out

def make_relation(s,engine,budget=LIMIT):
    r,k,_=BANKS[engine]
    need(type(s)is ck.Seal and s.used==data_end(s.packet),'clean packet')
    need(type(budget)is int and 0<=budget<=LIMIT,'setup cap')
    m=r.Meter(budget);beam=r.beam
    rom=beam.Factors(beam.public(),m)
    scans=0
    def sites():
        nonlocal scans
        scans+=1
        return ck.decode(s.packet)
    notes={}
    capacity=min(96-6*(s.packet[7]>>3),15*512-s.used)
    relation=b''
    try:
        if m.op('Gt',s.light,8):state='wide'
        elif m.op('Eq',s.fixed,15):state='fixed'
        elif m.op('Lt',capacity,5):state='no room'
        else:
            swap,dim,sums,anchors=axis(m,sites,s.fixed)
            notes.update(dim=dim,sums=sums,anchors=anchors,swapped=swap)
            col,n=collapse(m,sites,beam,k,rom,swap,anchors)
            notes.update(groups=n)
            status=contacts(m,beam,k,rom,col,anchors,notes)
            exact_ties(m,sites,swap,anchors,status,notes)
            relation=encode(m,swap,anchors,status,capacity,notes)
            state='ready'if relation else 'no room'
    except r.Stop:
        relation=b'';state='setup limit'
    need(m.credits<=budget and m.width<=1023 and m.mul_width<=511,'setup')
    raw=s.packet;used=s.used
    if relation:
        need(not any(raw[used:used+len(relation)]),'no slack')
        p=raw[:used]+relation+raw[used+len(relation):]
        s=s._replace(packet=p,digest=sha(p),used=used+len(relation))
    need(s.used<=7680 and len(s.packet)==15872,'layout')
    # Each cold scan pays the complete original occupied prefix. The relation
    # writer appends in existing padding. No new packet read is required by it.
    cold=scans*512*((used+511)//512)
    # A construction that never scans sites still reads the metadata.
    receipt=dict(status=state,fee=m.credits,denied=m.denied,units=dict(m.units),width=m.width,mult=m.mul_width,
        scans=scans,source_reads=cold,public_reads=rom.size,loads=rom.count,
        bytes=len(relation),old_bytes=6*(raw[7]>>3),used=s.used,prior=sha(raw),packet=s.digest,notes=notes)
    return s,receipt
