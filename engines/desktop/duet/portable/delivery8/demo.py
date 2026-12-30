"""One CPU-only raw replay. Keep the original source separate from its independent pin."""
from pathlib import Path
import sys,argparse,json
H=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(H/'delivery8'),str(H/'duet8'),str(H/'demand6/oracle')]
import duet,fees,binding,physical
from duet import need
def example(raw,q,cap,method,pin=None):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'domain')
    public=None if method=='DuetLocal'else duet.Session()
    here,r=binding.build(raw,public,method)
    if pin is not None:r=binding.check(raw,r.packet,method,public,pin)
    packet,stats=fees.setup(raw,method,public.public if public else None)
    need(r.packet==packet,'identity')
    v=r.paid(q,cap)
    if not v['denied']:
        t=r.ask(q)
        need((t.outcome,t.words,t.route)==(v['outcome'],v['words'],v['route']),'plain decision')
    else:need(v['outcome']=='HOLD' and not v['words'],'no partial answer')
    bounds=physical.intervals(*physical.group(raw),q)
    w,tie=physical.nearest(bounds)
    truth,margin=physical.decision(bounds,w)
    if v['outcome']=='YES':need(physical.decision(bounds,v['words'])[0]=='YES','actual error')
    else:need(v['outcome']in (truth,'HOLD'),'exclusion')
    return dict(receipt=here,pin_checked=pin is not None,q=q,cap=cap,setup=stats['setup'],startup=stats['init'],
        setup_public_bytes=stats['public_read'],online=v['credits'],status=v['outcome'],denied=v['denied'],words=physical.fmt(v['words']),
        independent=dict(feasibility=truth,nearest=physical.fmt(w),ties=tie))
def main():
    p=argparse.ArgumentParser()
    p.add_argument('raw',type=Path)
    p.add_argument('q',type=int)
    p.add_argument('--cap',type=int,default=24576)
    p.add_argument('--method',choices=duet.NAMES,default='Duet')
    p.add_argument('--pin',type=Path)
    a=p.parse_args()
    record=json.loads(a.pin.read_bytes())if a.pin is not None else None
    print(json.dumps(example(a.raw.read_bytes(),a.q,a.cap,a.method,record),sort_keys=True,indent=2))
if __name__=='__main__':main()
