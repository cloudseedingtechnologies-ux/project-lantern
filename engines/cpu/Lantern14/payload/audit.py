"""Audit the two profiles, wrapped and stored inputs, and exact changes from the owner copy."""
import struct,io,sys,csv,zlib,json
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import native,mean_check,extra_tail,packwire
from native import check,dump,digest,write
RESULTS=HERE/'results'
u=F(1,1<<1074)
def reject(fn,what):
    try:fn()
    except ValueError:return what
    raise ValueError('control did not reject '+what)
def read_capture(name):
    return zlib.decompress((RESULTS/(name+'.zlib')).read_bytes())
def as_csv(rows):
    f=io.StringIO()
    h=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    h.writeheader();h.writerows(rows)
    return f.getvalue().encode()
def wire_match(raw,frame,wire):
    parts=[];s=io.BytesIO(frame)
    for _ in range(8):
        n,=struct.unpack('<I',s.read(4))
        p=s.read(n);check(len(p)==n,'packet size');parts.append(p)
    hot,hdr,k,*planes=parts
    check(not s.read() and len(hot)==1024 and len(hdr)==832 and hdr[1]==255,'layout')
    check(zlib.crc32(hdr[:828])==struct.unpack_from('<I',hdr,828)[0],'header CRC')
    check(tuple(map(zlib.crc32,parts[2:]))==struct.unpack_from('<6I',hdr,2),'payload CRC')
    v=wire.values(hdr,tuple(planes))[0]
    check(raw[128:]==hot[:512]+wire.cold_key(k)+hot[512:]+v,'independent packet roundtrip')
def build_check(parent,inputs):
    b=json.loads((RESULTS/'build.json').read_bytes())
    check({**b,'builds':{}}==json.loads((RESULTS/'preflight.json').read_bytes()),'preflight receipt')
    data=native.setup(parent,inputs)
    check(native.source(parent)==b['source'] and b['stdin']=={k:digest(v) for k,v in data.items()},'input/build pin')
    observed={n:read_capture(n) for n in ['split','strict','fine']}
    observed['grid']=zlib.decompress((parent/'results/capture.zlib').read_bytes())
    check(digest(observed['grid'])==b['parent_grid_sha256']=='bdf1f809135509efdba78fa204d121864ceb9ff1d8e0a412b4fb96f3dcb30231','main')
    refs={k:dict(bytes=len(s),sha256=digest(s)) for k,s in observed.items()}
    expected={kind+'-'+str(e):refs[kind if kind in ('grid','split') else ('fine' if e==5 else 'strict')]
              for kind in data for e in ([0,5] if kind in ('grid','split') else [0,4,5])}
    check(set(b['builds'])=={'O0','O3','ubsan'} and all(r['runs']==expected for r in b['builds'].values()),'run records')
    return digest(dump(b)),observed

def grade(parent,inputs,desktop,record):
    build,observed=build_check(parent,inputs)
    sys.path.insert(1,str(desktop))
    import gate,stress,stream,desktop_check,weights,judge,wire,metrics as M,reference as R
    check(R.TAU==F(1,10) and len(M.MANDATORY)==12,'contract')
    for mod in [weights,judge,wire,M,R]:
        check(Path(mod.__file__).resolve().parent==desktop.resolve(),'reader identity')
    def witness(proof):
        tags=[g for g,a,b in proof]
        cls=desktop_check.policies(proof,tags)
        enclosures=[gate._exp(g) for g in tags]
        L=sum(l for l,h in enclosures); H=sum(h for l,h in enclosures)
        truth={t:(F(l,H),F(h,L)) for t,(l,h) in zip(tags,enclosures,strict=True)}
        checks=weights.check(tags,cls,truth)
        check(all(checks[k]=='PASS' for k in ['proof','ordered','center_normalized','feasible_normalization']),'weights')
        return checks['proof']
    def small(raw,proof,row):
        # Tagged F5 scale applies only to the budget words, never the vectors.
        check(row['ok'] and row['mode']=='FP64' and raw==extra_tail.fixture(),'one-step input')
        center,truth,charge=gate._proof(raw,tuple(proof))
        y,z=[wire.doubles(bytes.fromhex(row[k]),64) for k in ['y','z']]
        B=tuple(x/32 for x in wire.doubles(bytes.fromhex(row['budget']),6))
        check(B==(0,u/32,0,u/32,0,u/16),'scaled component units')
        check(row['native']==row['z']==row['y']==(bytes(29*8)+b'\1'+bytes(35*8-1)).hex(),'unique FP64 answer')
        check(0<charge<=B[1] and gate._far(truth,center)<=B[1]**2,'tail weight budget')
        check(0<gate._diff(center,y)<=B[3]**2 and gate._far(truth,y)<=B[5]**2,'tail proxy')
        # Rebuild both outward charges directly from unrounded fractions.
        arithmetic=sum(abs(z0-z1) for z0,z1 in zip(center,y,strict=True))
        for shift in (0,4,5):
            tick=u/(1<<shift)
            debits=[-((-cost)//tick)*tick for cost in (charge,arithmetic)]
            check(debits==[tick,tick] and M.box(y,z,sum(debits))==('PASS' if shift==5 else 'FAIL'),'budget granularity')
        check(tuple(gate._bits(t,'FP64') for t in center)==gate._words(row['native'],64,'FP64'),'direct rounding')
        a,b=extra_tail.prove()
        check(a*u<truth[29][0]<=truth[29][1]<b*u and all(t==(0,0) for i,t in enumerate(truth) if i!=29),'independent log bracket')
        check(1+99*(B[5]/u)<=10 and 1+99*F(2,16)>10,'scale boundary')
        return (a*u,b*u),B
    def parse(line,k):
        tag,rest=line.split(b' ',1)
        check(tag in (b'R',b'F5'),'unknown certificate format')
        return tag.decode(),stream.parse_row(b'R '+rest,k)
    def weight_terms(raw,proof):
        center,truth,charge=gate._proof(raw,tuple(proof))
        return center,witness(proof)
    def norms(p,q):
        return sum((a-b)**2 for a,b in zip(p,q,strict=True))
    def check_vector(row,direction,factors,budget):
        y,z=[wire.doubles(bytes.fromhex(row[k]),64) for k in ['y','z']]
        for t in factors:
            truth=tuple(x*t for x in direction)
            check(100*norms(z,truth)<=sum(x*x for x in truth),'original 10% test')
            check(norms(y,truth)<=budget[-1]**2,'stress proxy')
    def key(i,name,raw,frame,j,oldline,proof_hash,sl,fl):
        return dict(index=i,name=name,mode=stream.MODES[j//2],fallback=1-j%2,stored=digest(raw),frame=digest(frame),
                    query=digest(raw[:128]),scale='1',tolerance='1/10',policy='primary-full',build=build,
                    prior=digest(oldline),proof=proof_hash,strict=digest(sl),fine=digest(fl),tag=fl.split()[0].decode())
    old=json.loads((parent/'results/extras.json').read_bytes())
    baseline=zlib.decompress((parent/'results/extras.zlib').read_bytes())
    check(old['capture']==digest(baseline),'prior raw')
    roster={(s['case'],s['mode'],s['fallback']) for s in old['feasible_declines']}
    check(len(roster)==len(old['feasible_declines'])==14,'target list')
    f0,fs,ff=map(io.BytesIO,[baseline,observed['strict'],observed['fine']])
    priorledger=None if record else json.loads((RESULTS/'ledger.json').read_bytes())
    ledger=[];details=[];cases=[];controls=[];raws=[];passing=Counter();seen=set()
    for i,(name,raw,direction,factors,_) in enumerate(stress.samples()):
        frame=packwire.frame(raw);wire_match(raw,frame,wire);raws.append(raw)
        check((name,digest(raw))==(old['cases'][i]['case'],old['cases'][i]['raw_sha256']),'old identity')
        obs=[stream.parse(s,i,raw) for s in (f0,fs,ff)]
        check(obs[0]==obs[1]==obs[2],'changed mass evidence')
        proof,ph=obs[0];center,wp=weight_terms(raw,proof)
        for j in range(6):
            oldline,sl,fl=f0.readline(),fs.readline(),ff.readline()
            prev=stream.parse_row(oldline,j);s=stream.parse_row(sl,j);tag,r=parse(fl,j)
            check(prev['ok']==(old['cases'][i]['decisions'][j]=='A'),'old status')
            identity=key(i,name,raw,frame,j,oldline,ph,sl,fl)
            k=len(ledger);pid=digest(dump(identity))
            entry=dict(id=pid,**identity)
            expected=priorledger[k] if priorledger is not None else entry
            check(judge.binding(expected,entry)=='PASS','detached binding')
            ledger.append(entry)
            mode=r['mode'];fb=r['fallback'];ident=(name,mode,fb)
            legal=stress.representable(direction,factors,mode)
            requested=ident in roster
            check((legal and not prev['ok'])==requested,'membership')
            check(r['ok']==legal,'fine profile did not match grid')
            check(not s['ok'] or sl==fl,'override of a valid strict row')
            check((tag=='F5')==(not s['ok'] and r['ok']),'branch')
            if not requested:
                check(oldline==sl==fl and gate.verify(raw,r,proof),'prior altered')
                state='kept' if r['ok'] else 'excluded'
            else:
                check(ident not in seen and r['ok'],'request pairing');seen.add(ident)
                if tag=='R':
                    check(s['ok'] and mean_check.verify(raw,s,proof),'mean proof')
                    # Document which historical sufficient rule the new proof replaces.
                    try:gate.verify(raw,s,proof)
                    except ValueError as exc:check(str(exc)=='weight budget','legacy reason')
                    else:raise ValueError('unexpected legacy acceptance')
                    B=wire.doubles(bytes.fromhex(s['budget']),6)
                    mu=mean_check._identity(raw)[0]
                    check(center==mu and all(tuple(x*t for x in direction)==mu for t in factors),'center and independent truth')
                    if j==0:controls.extend([name+' / '+x for x in mean_check.controls(raw,s)])
                    axes=[i for i,v in enumerate(mu) if v];check(len(axes)<=1,'one-axis test')
                    c=axes[0] if axes else 0
                    target=(mu[c],mu[c]);state='recovered_standard'
                else:
                    check(sl==oldline and gate.verify(raw,s,proof),'strict refusal')
                    target,B=small(raw,proof,r);c=29;state='recovered_extended'
                    if fb:
                        controls.append(reject(lambda:stream.parse_row(fl,j),'unrecognized F5 in standard parser'))
                        controls.append(reject(lambda:gate.verify(raw,r,proof),'F5 without scale'))
                        controls.append(reject(lambda:parse(b'F6 '+fl.split(b' ',1)[1],j),'invalid tag'))
                        controls.append(reject(lambda:small(raw,proof,{**r,'budget':'00'*48}),'lost positive radius'))
                        check(judge.binding(entry,{**entry,'fallback':0})=='FAIL' and judge.binding(entry,None)=='HOLD','binding controls')
                        controls+=['mismatched fallback','missing binding']
                y,z=[wire.doubles(bytes.fromhex(r[k]),64) for k in ['y','z']]
                check_vector(r,direction,factors,B)
                check(not any(v for l,v in enumerate(center) if l!=c),'inactive nominal')
                claims=dict(format=M.format_ok(z,mode),accuracy=M.delivery(target,c,z),weight_witness=wp,
                            **M.link_claims(c,target,y,z,B,center[c],center[c],target))
                check(set(claims)==M.MANDATORY and judge.eligible(True,claims,judge.binding(expected,entry))=='PASS','12 predicates')
                err=max(abs(z[c]/t-1) for t in target) if any(target) else None
                width={'FP64':8,'FP32':4,'BF16':2}[mode]
                word=int.from_bytes(bytes.fromhex(r['native'])[width*c:width*(c+1)],'little')
                details.append(dict(case=name,output_format=mode,fallback='on' if fb else 'off',standard='PASS' if s['ok'] else 'REFUSED',
                   with_extension='PASS',certificate='binary64 + mean proof' if tag=='R' else 'F5 only',
                   coordinate=c if any(target) else 'all zero',native_word='0x'+format(word,'0'+str(2*width)+'x'),
                   actual_hex=float.hex(float(z[c])),error_percent_upper=extra_tail.dec(100*err,18,True) if err!=None else 'exact zero',
                   E_pre=str(B[5]) if tag=='R' else '2^-1078',proof_id=pid,**{t:claims[t] for t in sorted(claims)}))
            if r['ok']:check_vector(r,direction,factors,B if requested else wire.doubles(bytes.fromhex(r['budget']),6))
            passing[state]+=1
            cases.append(dict(index=i,case=name,format=mode,fallback=int(fb),attainable=int(legal),
                    old=int(prev['ok']),standard=int(s['ok']),extended=int(r['ok']),state=state,proof_id=pid))
    check(not any(f.read() for f in (f0,fs,ff)) and len(ledger)==120 and roster==seen,'input length / set equality')
    check(priorledger is None or ledger==priorledger,'ledger')
    check(passing=={'kept':70,'excluded':36,'recovered_standard':12,'recovered_extended':2},'transitions')
    guards=io.BytesIO(observed['split'])
    for i,raw in enumerate(native.variants(raws)):
        p,_=stream.parse(guards,i,raw)
        for j in range(6):
            r=stream.parse_row(guards.readline(),j)
            check(gate.verify(raw,r,p) and r['ok'] and any(bytes.fromhex(r['z'])),'split result')
            check(wire.doubles(bytes.fromhex(r['budget']),6)[1]>0,'debit after split')
    check(not guards.read(),'split input count')
    stats=dict(source=build,transitions=passing,profiles={'standard':82,'four_extra_bits':82,'five_extra_bits':84},
               old_grid_unchanged=3708,negative_controls=controls,split_tie_returns_with_positive_weight_debit=12,
               recovered_with_twelve_predicates=len(details),ledger=digest(dump(ledger)),frames=20,real_V72='HOLD')
    for name,buf in [('ledger.json',dump(ledger)),('verdict.json',dump(stats)),('Lantern_14.csv',as_csv(details)),('all120.csv',as_csv(cases))]:
        if record:write(RESULTS/name,buf)
        else:check((RESULTS/name).read_bytes()==buf,'changed '+name)
    print('Verified',dict(passing),'| challenges',len(controls),'| split-tie checks 12/12 | original grid unchanged')
if __name__=='__main__':
    grade(*[Path(p).resolve() for p in sys.argv[1:4]],record=sys.argv[4:]==['--record'])
