"""Source-only seal audit including all 62 legal stripe ticks, even absent from the supplied requests."""
from pathlib import Path
import sys,json,hashlib
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import stripe, stripe_oracle as oracle
from stripe_inputs import samples,physical,sha,need,dump
c=stripe.c
def cross(s,sites):
    swap,profile=c.decode(s)
    qcheck=Counter();h=hashlib.sha256()
    for b in (-1,1):
        for a in range(-15,16):
            q=(b,a)if swap else(a,b)
            g=oracle.project(sites,q);iv=oracle.ranges(g)
            for j,(odd,e,t) in profile.items():
                desired=oracle.affine_sign(g,iv,j,2048,odd<<e)
                coded=stripe.symbol(c.shore.Meter(100).op,t[b],a+15)
                need(coded==c.UNKNOWN or desired==coded,('relation',a,b,j,coded,desired))
                qcheck['claims'if coded!=c.UNKNOWN else 'unresolved']+=1
                qcheck['zero'if odd==0 else 'midpoint']+=1
                qcheck['exact']+=coded==0
                h.update(bytes([a+15,b+1,j,coded+1,desired+1]))
    return dict(qcheck),h.hexdigest()
def prior_cost(plan):
    v=plan.setup-plan.probe-plan.state.screen-plan.state.extra
    need(0<=v<=c.LIMIT,'pre-existing fee')
    return v

def check_setup(r,engine,obj,raw):
    z,bill=stripe.prepare(obj,engine)
    old=obj.state;packet=z.state.packet;v=prior_cost(obj)
    alt,b2=c.make_relation(old,engine,c.LIMIT-v)
    if bill['fee']<=c.LIMIT-v:need(alt==z.state and b2==bill,'residual cap')
    else:need(alt==old and b2['status']=='setup limit','residual fallback')
    need(alt.used<=7680 and alt.digest==sha(alt.packet),'digest')
    need(alt.packet[:old.used]==old.packet[:old.used] and
         alt.packet[alt.used:]==old.packet[alt.used:] and
         tuple(c.ck.decode(alt.packet))==tuple(c.ck.decode(old.packet)),'prefix conservation')
    need(tuple(r.arc.witness.proofs(alt.packet))==tuple(r.arc.witness.proofs(old.packet)),'prior proof preservation')
    need(bill['bytes']+bill['old_bytes']<=96 and z.setup==obj.setup+bill['fee'],'charges')
    need(z.reads==obj.reads+bill['source_reads']+bill['public_reads'],'reads')
    need(bill['fee']==sum(c.shore.fast.price[k]*v for k,v in bill['units'].items()),'setup tariff')
    return z,dict(receipt=bill,prior_fee=v,within_residual=alt==z.state,prior_setup=obj.setup,prior_reads=obj.reads,
                     total_setup=z.setup,total_reads=z.reads)
def run():
    results={}
    input_data=list(samples())
    for engine,(r,k,_)in c.BANKS.items():
        sums=Counter();peaks=Counter();rows={}
        for name,w,qs in input_data:
            obj=r.make(w,len(qs))
            z,row=check_setup(r,engine,obj,w)
            bill=row['receipt']
            measured,trace=cross(z.state,physical(w))
            sums.update(measured)
            sums['fee']+=bill['fee'];sums['sources']+=bill['source_reads']
            sums['public']+=bill['public_reads'];sums['prior_setup']+=obj.setup
            sums['prior_reads']+=obj.reads
            sums['residual_ok']+=row['within_residual']
            detail=dict(fee=bill['fee'],combined=row['prior_fee']+bill['fee'],used=bill['used'],
                        added=bill['bytes'],total=bill['bytes']+bill['old_bytes'],width=bill['width'],
                        mult=bill['mult'],reads=bill['public_reads'],scans=bill['scans'])
            for label,v in detail.items():peaks[label]=max(peaks[label],v)
            rows[name]=dict(raw=sha(w),**row,checks=measured,trace=trace)
        results[engine]=dict(rows=rows,totals=sums,peak=peaks,rom=oracle.rom_reference(r,k))
    for key in results['Shore']['rows']:
        a=results['Shore']['rows'][key];b=results['Ripple']['rows'][key]
        need(a['receipt']['packet']==b['receipt']['packet'],'different relation')
    return results
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
