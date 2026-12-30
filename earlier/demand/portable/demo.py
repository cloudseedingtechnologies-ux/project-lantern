"""Bounded scalar attention receiver demonstration. Use python3 -IBS demo.py --self-test."""
from pathlib import Path
import argparse,sys,hashlib,json
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'parcels'),str(HERE/'demand6'),str(HERE/'demand6'/'kit')]
import branch,bill,choice,charge,parcel
from parcel import need
def sha(t):return hashlib.sha256(t).hexdigest()
def answer(raw,q,cap=24576):
    image=parcel.Four(raw).packet
    bits,y=parcel.three(raw)
    parcel.verify_three(raw,y)
    z=charge.charged(image,q,cap)
    out=[]
    for name in ('Line102','Branch102'):
        client=branch.Client(raw,name)
        r=bill.charged(client.packet,q,name,cap)
        if cap==24576:
            a=client.ask(q)
            need((a.outcome,a.words)==(r['outcome'],r['words'])==(z['outcome'],z['words']),'full-cap disagreement')
        out.append((name,r))
    out.append(('Four',z))
    return dict(input_sha256=sha(raw),q=q,cap=cap,three_bits=bits,three_sha256=sha(y),four_sha256=sha(image),matched_at_full_cap=cap==24576,
         results={m:dict(status=t['outcome'],words=' '.join('%04x'%x for x in t['words']),pages=t['pages'],
          credits=t['credits'],denied=t['denied'],stage=t['stage'],route=t['route'])for m,t in out})
def test():
    known={'joint39_0':(1,'0001 0000 0000 0000'),'joint39_1':(1,''),'linear30q16_0':(16,''),'linear30q16_1':(16,'0004 0000 0000 0000'),
           'above':(1,'bf01 bf01 bf01 bf01'),'below':(1,'bf00 bf00 bf00 bf00'),
           'sign_only':(12,'bf7e 3f02 8000 3f00'),'ties':(-1,'8000 0000 bf00 3f02')}
    results={}
    for name,(q,text)in known.items():
        raw=(HERE/'samples'/(name+'.bin')).read_bytes()
        v=answer(raw,q);results[name]=v
        for m,t in v['results'].items():
            need((t['words'],t['status'])==(text,'YES'if text else'IMPOSSIBLE'),'answer')
        client=parcel.Four(raw)
        cost=v['results']['Four']['credits']
        for cap in (0,cost-1,cost):
            k=charge.charged(client.packet,q,cap)
            need(k['credits']<=cap,'cap')
            if cap<cost:need(k['outcome']=='HOLD'and not k['words']and k['denied'],'denial')
            else:need(k['credits']==cost and k['outcome']==v['results']['Four']['status'],'exact cap')
    z=answer(bytes(20480),-16)
    need(z['results']['Four']['words']=='0000 0000 0000 0000','zero')
    errors=[]
    def reject(reason,f,*args):
        try:f(*args)
        except ValueError:errors.append(reason);return
        raise AssertionError(reason)
    reject('size',parcel.Four,raw[:-1])
    reject('tick',parcel.Four,b'\x81\x00'+raw[2:])
    reject('wrong stream',parcel.Four,bytes(20480),client.packet)
    reject('padding',parcel.Four,raw,client.packet[:-1]+b'\x01')
    reject('zero q',client.ask,0)
    reject('bool q',client.ask,True)
    reject('q too large',client.ask,-17)
    reject('budget above cap',charge.charged,client.packet,1,24577)
    packed=parcel.three(raw)[1]
    reject('archive padding',parcel.unthree,packed[:-1]+b'\x01')
    reject('other archive',parcel.verify_three,bytes(20480),packed)
    return dict(status='PASS',controls=errors,samples=results,zero=z)
def main():
    if sys.argv[1:]==['--self-test']:a=test()
    else:
        cli=argparse.ArgumentParser()
        cli.add_argument('file',type=Path);cli.add_argument('tick',type=int);cli.add_argument('--cap',type=int,default=24576)
        v=cli.parse_args()
        a=answer(v.file.read_bytes(),v.tick,v.cap)
    print(json.dumps(a,indent=2,sort_keys=True))
if __name__=='__main__':main()
