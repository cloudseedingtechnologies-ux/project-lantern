"""Rebuild records and join by raw digest, label, degree, method and stored tree digest."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *
from freeze import get,check,METHODS
import device as d,codec,rom,arc_math
sys.path.insert(0,str(HOME))
from audit2.seal_review import check as echo
from polynomial_review.verify import verify as poly
from codec_review.verify import verify as packet, verify_rom
def check_moments(raw,m,gt,ht,hs):
    # Check all H records against physical cuts, and G-tight extremal support via page grouping.
    # Direct enclosing boxes are checked for every vote by trace_audit.
    table=[tuple(row) for row in ROW.iter_unpack(raw)]
    width=2048
    lk=packed.plan('B',m)
    for slot in range(1,32):
        h=slot.bit_length()-1
        sz=2048>>h
        st=sz*(slot-(1<<h))
        part=table[st:st+sz]
        bins=ind.grouped(part)
        members=[k for k,v in bins.items()if any(v[1:])]
        hi,lo=max(bins),min(bins)
        support=(min(members,default=129),max(members,default=-129))
        block=ht[512*(slot-1):512*slot]
        expected=ind.upper(bins,1,m)
        need(expected==hs[512*(slot-1):512*slot],'H stack')
        cut=sum(lk)
        need(block==expected[:cut]+b''.join(x.to_bytes(2,'little',signed=True)for x in (lo,hi,*support))+bytes(512-cut-8),'H tight')
        local=[]
        for start in range(0,sz,128):
            local.extend(k for k,v in ind.grouped(part[start:start+128]).items() if any(v[1:]))
        r=gt[512*(slot-1):512*slot]
        need(r[cut:]==b''.join(x.to_bytes(2,'little',signed=True)for x in (lo,hi,min(local,default=129),max(local,default=-129)))+bytes(512-cut-8),'G-tight')
def examine(folder,dst):
    check()
    pin_originals()
    label=json.loads((folder/'meta.json').read_bytes())['panel']
    seed=bytes.fromhex(get('seed.json')['hex']) if label=='blind' else None
    original=meter.table()
    new=[t for t in METHODS if t not in BASE]
    tabs=d.tables(new,original)
    need(verify_rom(tabs['Pack3'][5676:22420]) and not any(tabs['Pack3'][22420:]),'pack table')
    need(tabs['Pack3'][:5676]==tabs['E31'][:5676],'shared precision')
    for t in ('Mix','MixU','MixG','MixL'):
        need(verify_rom(tabs[t][30000:46744]) and not any(tabs[t][46744:]),'mix table')
    idx=Counter((r['panel'],r['name'],r['raw'],int(r['m']),r['method'],r['tree']) for r in rows(folder/'ledger.csv'))
    checks=Counter()
    eq=[];transcript=[]
    pins={k:digest(b) for k,b in sorted(tabs.items())}
    for ix,(p,n,f,m,raw,qs,reuse) in enumerate(data(label,seed)):
        rid=digest(raw)
        ref=list(ROW.iter_unpack(raw))
        roots,_=baseline_seal(raw,m,BASE)
        check_moments(raw,m,roots['GTight'],roots['HTight'],roots['HStack'])
        need(ind.check(ref,m,roots['P']),'Astra')
        need(roots['X']==roots['P'],'same layout')
        for key in ('S23','S31'):
            occ=len({k for k,*_ in ref})
            if occ<=int(key[1:]):need(s.verify(roots['P'],roots[key],m,ref),'sparse root')
            else:need(roots[key]==roots['P'],'dense')
        for tag in ('G','GTight'):
            u=roots[tag]
            if tag=='G':continue
            for i in range(31):
                cut=512*i;l=sum(packed.plan('B',m))
                need(u[cut:cut+l]==roots['G'][cut:cut+l],'G vs tight')
        for t in new:
            buf=d.build(t,raw,m,tabs[t])
            if t in d.E:need(echo(raw,m,t,buf),'echo packed')
            elif t=='Pack3':
                need(packet(raw,buf[:1536]) and not any(buf[1536:]),'lossless')
                need(buf[:1536]==codec.histogram(codec.decode_literal(buf[:1536])[0]),'canonical')
            else:
                need(poly(raw,t,buf,tabs[t]),'polynomial')
                if t.startswith('Mix'):need(packet(raw,buf[512:2048]),'backup')
            roots[t]=buf
        need(len(roots)==len(METHODS),'all methods')
        for t,b in roots.items():
            h=digest(b)
            need(idx.pop((p,n,rid,m,t,h),0)==4,'identity')
            transcript.append((p,n,rid,m,t,h))
            checks[t]+=1
        if ix%40==39:print(ix+1,flush=True)
    need(not idx,'leftovers')
    jwrite(dst,dict(panel=label,status='PASS',checks=dict(checks),digests=pins,transcript=digest(dump(transcript).encode())))
    print(label,sum(checks.values()))
if __name__=='__main__':examine(*map(Path,sys.argv[1:]))
