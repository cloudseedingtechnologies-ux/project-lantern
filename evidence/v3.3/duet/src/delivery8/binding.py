"""A response alone cannot identify the input. Tiny, post-study transfer control.
Only an independently trusted raw pin can make a claim about a particular original.
"""
import sys,hashlib,struct,json
from pathlib import Path
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H/'duet8'))
import duet
from duet import need
def sha(b):return hashlib.sha256(b).hexdigest()
def build(raw,session,method='Duet'):
    client=duet.Client(raw,method,None if method=='DuetLocal'else session)
    return dict(format='scalar-5h-2048/duet-1',raw=sha(raw),packet=sha(client.packet),method=method),client
def check(raw,packet,method,session,independent_pin):
    need(type(independent_pin)is dict and type(raw)is bytes and type(packet)is bytes,'identity data')
    need(independent_pin==dict(format='scalar-5h-2048/duet-1',raw=sha(raw),packet=sha(packet),method=method),'pin')
    return duet.Client(raw,method,None if method=='DuetLocal'else session,packet)
def change(b,i):
    s=bytearray(b)
    s[i]^=1
    return bytes(s)
def main():
    session=duet.Session()
    rows=[(i%31-15,(-1)**i,i%5-2,0)for i in range(2048)]
    def physical(k):return b''.join(struct.pack('<5h',k,*x)for x in rows)
    a,b=physical(0),physical(128)
    pin,client=build(a,session)
    packet=client.packet
    p2,other=build(b,session)
    need(pin['raw']!=p2['raw'] and other.packet==packet,'response equivalence')
    need(duet.Client(b,'Duet',session,packet).packet==packet,'recomputed response')
    check(a,packet,'Duet',session,pin)
    check(b,packet,'Duet',session,p2)
    failures=[]
    def refuse(key,f):
        try:f()
        except ValueError:failures.append(key)
        else:raise AssertionError(key)
    refuse('swapped original',lambda:check(b,packet,'Duet',session,pin))
    refuse('wrong receipt',lambda:check(a,packet,'Duet',session,p2))
    refuse('no receipt',lambda:check(a,packet,'Duet',session,None))
    refuse('wrong method',lambda:check(a,packet,'Parity',session,pin))
    refuse('missing method',lambda:check(a,packet,'Duet',session,{k:v for k,v in pin.items()if k!='method'}))
    for i in (0,1,63,509,8191,15871):
        x=change(packet,i)
        refuse('changed packet '+str(i),lambda:check(a,x,'Duet',session,pin))
        refuse('edited packet and matching claim '+str(i),lambda:check(a,x,'Duet',session,dict(pin,packet=sha(x))))
    refuse('short input',lambda:build(a[:-1],session))
    refuse('physical value overflow',lambda:build(struct.pack('<h',129)+a[2:],session))
    refuse('altered public step',lambda:duet.Session(change(session.public,0)))
    refuse('altered table entry',lambda:duet.Session(change(session.public,65071)))
    for q in (0,-17,17,True):
        refuse('invalid address '+repr(q),lambda:client.ask(q))
    for q in range(-16,17):
        if q:need(client.ask(q)==other.ask(q),'all query results')
    print(json.dumps(dict(original=pin,alternate=p2,packet_bytes=len(packet),queries=32,valid=2,refusals=failures),sort_keys=True,indent=2))
if __name__=='__main__':main()
