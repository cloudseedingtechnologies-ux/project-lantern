"""Decision oracle, budget controls and explicit per-address evidence for Orbit."""
from pathlib import Path
import sys,json,hashlib,struct,lzma,csv,os
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/'plane_truth')]
import switch as sw,reader as r,oracle
from powers import need,sha,build
sp=sw.split
METHODS=(*r.METHODS,'Split','Switch')
def fmt(v):return ' '.join(f'{w:04x}'for w in v)
def numeric(v):return tuple(w if w!=32768 else 0 for w in v)
def dumps(t):return json.dumps(t,separators=(',',':'),sort_keys=True,allow_nan=False)
def tag(t):return sha(dumps(t).encode())
def get(p):return json.loads(p.read_bytes())
def write(p,b):
    with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(b==p.read_bytes(),'write')
def snapshot(p,t):write(p,(dumps(t)+'\n').encode())
def listing(p):return {k.name:sha(k.read_bytes()) for k in sorted(p.iterdir()) if k.name!='receipt.json'}
def wire6(rows):return b''.join(struct.pack('<6h',*t)for t in rows)
def truth(rows,q):
    ref=oracle.reference(rows,q)
    k=ref.closest
    possible=ref.feasibility
    need(possible in ('POSSIBLE','IMPOSSIBLE')and k is not None,'physical unresolved')
    need(ref.check(k)[0]==('PASS' if possible=='POSSIBLE'else 'FAIL'),'physical mismatch')
    mask=ties=0
    for j,c in enumerate(ref._fixed):
        if c is None:continue
        n,d=c
        if n==0:mask+=1<<j;continue
        t=abs(n)<<133
        shift=max(0,(t//d).bit_length()-8)
        step=d<<shift
        if 2*(t%step)==step:ties+=1<<j
    return ref,k,possible,mask,ties
def compare(ref,k,possible,z):
    y,w=z['decision'],tuple(z['words'])
    need(y in ('HOLD','YES','IMPOSSIBLE') and len(w)==(4 if y=='YES'else 0),'return contract')
    need(z['credits']<=24576 and z['visits']<=15 and z['attempts']<=10,'runtime limits')
    if y=='IMPOSSIBLE':need(possible=='IMPOSSIBLE','false exclusion')
    if y!='YES':return 0,0
    need(possible=='POSSIBLE' and ref.check(w)[0]=='PASS','bad actual words')
    return int(numeric(w)!=numeric(k)),int(numeric(w)==numeric(k)and w!=k)
def ratio_box(ref,stage):
    f,dots,v,hit,y,w,route,risk=stage
    need(f in (108,532)and len(dots)==5 and dots[0]>0,'numerator')
    need(ref.contains_y(tuple(x-2 for x in v),tuple(x+2 for x in v),1<<(f+133)),'box')
    # Re-create jammed centers using unrestricted division outside the candidate reader.
    for n,c in zip(dots[1:],v):
        quo,rem=divmod(n<<(126+f),dots[0])
        need(c==quo+int(bool(rem) and quo%2==0),'round to odd')
    if y=='YES':need(ref.check(w)[0]=='PASS','stage delivery')
    elif y=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','stage exclusion')
    need((route=='zero')==ref._zero,'zero witness')
def ceiling(s,z,m):
    j,n=s.n,z['bins']
    if not s.supported:return 0
    if m=='Direct':return 36*j+800
    if m=='Near':return 11*j+15*n+800
    if m=='Far':return 11*j+49*n+1706
    if 11*j+69*n<=21976:return 11*j+69*n+2600
    return 11*j+49*n+1706
def check_cap(s,a,b,m,z):
    if z['denied'] is not None:return []
    paid=z['credits']
    need(1<=paid<=24576,'price')
    need(r.ask(s,a,b,m,paid)==z,'exact budget')
    cuts=[]
    for c in (paid-1,0):
        denied=r.ask(s,a,b,m,c)
        need(denied['decision']=='HOLD'and not denied['words']and denied['credits']<=c and denied['denied']
             and not denied['stages'],'partial answers')
        cuts.append([c,denied['credits'],denied['denied']])
    return cuts

F1='id group name family raw unpacked j used Pbound selected selected_sha orbit_sha split_sha screen split_seal split_raw split_public split_payload queries'.split()
F2='id ordinal a b designated truth nearest zero ties scores method packet outcome delivered nonnearest zero_sign credits visits public attempts depth kind stopped width mult cuts low_contact evidence'.split()
F3='id ordinal a b fraction mass numerators centers active'.split()
def field(z):return ' '.join(format(x,'x')for x in z)
def quote(d):
    # Quoted bytes for a checked result. No producer summary is accepted as proof.
    return tag(d)
def entry(uid,grp,name,family,rows,qs,targets,prior,orig,wire,book,ledger,boxes,counter,strict):
    key=wire6(rows)
    raw=r.pack(rows)
    seal=r.prepare(raw)
    j=seal.n
    need(sp.pack(rows)==raw and sp.unpack(raw)==tuple(rows),'physical wire')
    need(j==len(set(t[:2]for t in rows)) and j>=1,'sites')
    need(len(set(qs))==len(qs),'duplicate address')
    if seal.supported:
        sites=list(r.decode(seal.packet))
        need(sites==[(x,y,tuple(v))for x,y,v in r.combine(rows)]and seal.used==2+(110*j+7)//8,'prefix')
        need(not any(seal.packet[seal.used:]),'padding')
        if strict:
            for m in r.METHODS:
                h=r.receive(raw,seal.packet,m,r.receipt(seal,m))
                u=h.request(*qs[0])
                need(u['binding']==r.receipt(seal,m)and u['query']==qs[0],'client pin')
    hybrid=sw.start(raw)
    hx=sw.describe(hybrid)
    need(hx['route']==('Orbit' if seal.plan else 'Split'),'selection')
    if strict:need(sw.receipt(sw.receive(raw,hybrid.state.packet,sw.receipt(hybrid)))==sw.receipt(hybrid),'hybrid identity')
    base=sp.prepare_wire(raw)
    meta=sp.describe(base)
    if orig is not None:
        need((orig['raw'],orig['sites'],orig['setup'],orig['packet'],orig['raw_reads'],orig['public_reads'])==
             (seal.raw_sha,j,meta['setup'],meta['packet'],meta['raw_reads'],meta['public_reads']),'archive')
    if not seal.plan:need(hx['packet']==meta['packet'] and hx['setup']==meta['setup']+seal.setup,'hybrid fallback')
    else:need(hx['packet']==seal.packet_sha and hx['setup']==seal.setup,'hybrid')
    wire.write(raw)
    book.writerow([uid,grp,name,family,seal.raw_sha,sha(key),j,seal.used,seal.upper,hybrid.route,hx['packet'],
                 seal.packet_sha,meta['packet'],seal.setup,meta['setup'],meta['raw_reads'],meta['public_reads'],
                 meta['logical_payload'],len(qs)])
    probes=set()
    for i,(a,b) in enumerate(qs,1):
        ref,k,possible,zero,tie=truth(rows,(a,b))
        pn=len(ref._groups)
        expected=targets[i-1] if targets is not None else None
        if expected is not None:
            need((expected['a'],expected['b'],expected['verdict'],tuple(expected['words']),expected['ties'],expected['zero'])==
                (a,b,possible,k,tie,zero),'new truth')
        control=prior[i-1]if prior is not None else None
        marked=int(control['target']) if control is not None else 0
        common=[uid,i,a,b,marked,possible,fmt(k),zero,tie,pn]
        br=sp.ask(base,a,b)
        if control is not None:
            need((control['nearest'],control['feasible'])==(list(k),possible),'past truth')
            for key in ('a','b','words','decision','credits','visits','public_reads','attempts','route','bits'):
                need(control[key]==br[key],'past '+key)
        d={};rounds={}
        for m in METHODS:
            seen=()
            if m=='Split':
                z=br;pkt=meta['packet']
                kind=z['route'];denied='';width=mult='';depth=z['bits']
                need(sp.ask_plain(base,a,b)==(z['decision'],tuple(z['words'])),'split plain')
            elif m=='Switch':
                z=sw.ask(hybrid,a,b)
                pkt=hx['packet']
                need(z==d[hybrid.route],'switch event')
                kind=hybrid.route;denied='';width=z.get('width','');mult=z.get('mult','')
                depth=z['stages'][-1][0]if hybrid.route=='Orbit' else z['bits']
                need(sw.plain(hybrid,a,b)==(z['decision'],tuple(z['words'])),'switch clock path')
            else:
                z=r.ask(seal,a,b,m)
                pkt=seal.packet_sha if seal.supported else '-'
                width=z['width'];mult=z['mult'];denied=z['denied']or ''
                need(z['credits']<=ceiling(seal,z,m)and width<=1023 and mult<=511,'cost envelope')
                need(not denied or (z['decision']=='HOLD' and not z['words']and not z['stages']),'failed closed')
                if seal.plan:need(not denied,'plan denial')
                if m in ('Direct','Near')and seal.supported:need(not denied,'low denial')
                if seal.supported and m!='Direct':need(z['bins']==pn,'grouping')
                depth=0;kind='-'
                if not denied:
                    need((z['decision'],z['words'])==r.plain(seal,a,b,m),'plain result')
                    kind='/'.join(v[6] for v in z['stages']);depth=z['stages'][-1][0]
                    signature=(m,depth,kind,z['decision'])
                    if strict or signature not in probes:
                        seen=check_cap(seal,a,b,m,z)
                        probes.add(signature)
                    for stage in z['stages']:
                        f,t,mu,active,*_=stage
                        if f in rounds:need((t,mu)==rounds[f],'same precision')
                        else:
                            ratio_box(ref,stage)
                            rounds[f]=(t,mu)
                            # Projected active mask may differ from the direct group's. Record the mathematical mask.
                            boxes.writerow([uid,i,a,b,f,hex(t[0]),field(t[1:]),field(mu),15^zero])
                if m=='Near':
                    need((z['decision'],z['words'])==(d['Direct']['decision'],d['Direct']['words']),'regrouping')
            d[m]=z
            non,sign=compare(ref,k,possible,z)
            val=z['decision']
            if m=='Switch' and not seal.plan:need((val,z['words'])==(br['decision'],br['words']),'fallback difference')
            ledger.writerow(common+[m,pkt,val,fmt(z['words']),non,sign,z['credits'],z['visits'],z['public_reads'],z['attempts'],depth,kind,
                        denied,width,mult,dumps(seen),int(bool(z.get('stages') and z['stages'][0][-1])),quote(z)])
            c=counter[m];c[val]+=1;c['nonnearest']+=non;c['zero_sign']+=sign;c['fee']+=z['credits']
            c['peak']=max(c['peak'],z['credits']);c['cuts']+=len(seen);c['denied']+=int(bool(denied))
    return seal.raw_sha
def score(cases,out,strict):
    out.mkdir(mode=0o700)
    digests=set();bills={k:Counter()for k in METHODS}
    with lzma.open(out/'wires.xz','xb',preset=3)as wire,(out/'streams.csv').open('x',newline='') as f,lzma.open(out/'decisions.csv.xz','xt',newline='',preset=2)as g,lzma.open(out/'ratios.csv.xz','xt',newline='',preset=2)as h:
        w=[csv.writer(y,lineterminator='\n')for y in (f,g,h)]
        for b,header in zip(w,(F1,F2,F3)):b.writerow(header)
        for rec in cases:
            item=entry(*rec,wire,*w,bills,strict)
            need(item not in digests,'same wire')
            digests.add(item)
            print('checked',rec[0],rec[2],file=sys.stderr,flush=True)
    info=dict(files=listing(out),streams=len(digests),methods=bills)
    snapshot(out/'receipt.json',info)
    print(dumps(info))
