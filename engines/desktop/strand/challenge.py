"""Retrospective checks on the seven larger pilot packets plus identity and refusal controls."""
from pathlib import Path
import json,struct,sys
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H/'strand7'),str(H/'demand6')]
import wire,reader,tariff,fold,bill
from inputs import read,sha,dumps,need
def reject(log,case,fn,*a):
    try:fn(*a)
    except (ValueError,TypeError):log.append(case)
    else:raise ValueError('unexpected success '+case)
def main(records):
    observed=[]
    for r,raw in read(records/'old'):
        v=reader.seal(raw)
        size,mask,_,aa,bb,L,R,*_=reader.HEAD.unpack_from(v)
        if mask==15:continue
        J=len(reader.branch._used(reader.branch.relay._group(raw)))
        count=(6+3*(L+R)+(101*J+7)//8+511)//512
        if (size+511)//512<=count:continue
        p,t=tariff.setup(raw,'Strand')
        client=wire.Client(raw,'Strand',None,p)
        b=reader.branch.Client(raw)
        for q in r['queries']:
            a=bill.charged(b.packet,q,'Branch102')
            c=tariff.charged(p,q,'Strand')
            need(a['pages']>=c['pages']and a['credits']>=c['credits']and a['box']==c['box']and b.ask(q)==client.ask(q),'pilot')
        observed.append(dict(name=r['name'],raw=r['raw'],pilot_bytes=size,original_pages=count,new_bytes=t['bytes_used'],
                             new_pages=t['pages'],retained_parent=t['reuse'],calls=len(r['queries'])))
    need(len(observed)==7 and sum(o['calls']for o in observed)==28,'first-format loss')
    stuff=list(read(records/'snew'))
    a=stuff[24][1];b=stuff[25][1]
    c=wire.Client(a);d=wire.Client(b)
    logs=[]
    need(c.ask(1)!=d.ask(1)and wire.Client(a,archived=c.packet).ask(1)==c.ask(1),'pair controls')
    reject(logs,'wrong physical input',wire.Client,b,'Strand',None,c.packet)
    reject(logs,'missing image byte',wire.Client,a,'Strand',None,c.packet[:-1])
    reject(logs,'different arm',wire.Client,a,'StrandGrid',fold.Session(),c.packet)
    reject(logs,'trailing raw',wire.Client,a+b'\0')
    reject(logs,'out of range',wire.Client,struct.pack('<h',-129)+a[2:])
    for q in (17,0,-17,False,'1'):reject(logs,'bad address '+repr(q),c.ask,q)
    for cap in (-1,24577,True):reject(logs,'bad budget '+repr(cap),tariff.charged,c.packet,1,'Strand',None,cap)
    need(wire.Client(stuff[8][1]).packet==wire.Client(stuff[9][1]).packet,'equivalent exact grouped summaries')
    print(dumps(dict(status='PASS',pilot=observed,calls=28,rejected=logs)))
if __name__=='__main__':main(Path(sys.argv[1]))
