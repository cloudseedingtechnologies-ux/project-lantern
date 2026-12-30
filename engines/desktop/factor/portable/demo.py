"""Standalone standard-library reader. Supports the bounded scalar experiment only."""
from pathlib import Path
import argparse,hashlib,json,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import relay,side,zero102
READERS={'factor':relay.Receiver,'side':side.SideReceiver,'zero':zero102.SignedReceiver}
ALL=list(range(-16,0))+list(range(1,17))
def digest(b): return hashlib.sha256(b).hexdigest()
def emit(x):
    print(json.dumps(x,indent=2,sort_keys=True))
def observe(reader,q):
    a=reader.ask(q)
    return dict(q=q,status=a.outcome,words=' '.join('%04x'%x for x in a.words),route=a.route)
def need(ok,why):
    if not ok:raise ValueError(why)
def rejects(f,*a):
    try:f(*a)
    except ValueError:return
    raise ValueError('expected invalid input to be refused')
def test():
    exact=struct.pack('<5h',13,128,-128,64,0)*2048
    cancellation=(struct.pack('<5h',8,128,-99,71,-13)+struct.pack('<5h',8,-128,99,-71,13))*1024
    for reader in READERS.values():
        for b,words in [(exact,'3f80 bf80 3f00 0000'),(cancellation,'0000 0000 0000 0000')]:
            first=reader(b);p=first.packet
            need(len(p)==15872,'packet')
            r=reader(b,p)
            for q in ALL:
                a=observe(r,q)
                need(a['status']=='YES'and a['words']==words,'known exact mean')
            for i in (0,17,8198,15871):
                rejects(reader,b,p[:i]+bytes([p[i]^1])+p[i+1:])
            rejects(reader,b,p[:-1])
            rejects(reader,b,bytearray(p))
            for q in (True,False,0,17,-17,1.0,'1',None):rejects(r.ask,q)
        rejects(reader,exact,reader(cancellation).packet)
        for bad in (bytearray(exact),exact[1:],exact+b'X',struct.pack('<hh',129,-1)+exact[4:],exact[:-2]+struct.pack('<h',-129)):
            rejects(reader,bad)
    emit(dict(status='PASS',readers=list(READERS),exact_queries=3*2*32,rejected=3*(2*(6+8)+1+5)))
def read_n(f,n):
    with f.open('rb')as src:b=src.read(n+1)
    need(len(b)==n,'wrong length '+str(f))
    return b
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reader',choices=list(READERS),default='zero')
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--compare-packet',type=Path)
    p.add_argument('raw',type=Path,nargs='?')
    p.add_argument('q',type=int,nargs='*')
    a=p.parse_args()
    if a.self_test:
        if a.raw or a.q or a.compare_packet:p.error('run --self-test by itself')
        return test()
    if not a.raw:p.error('provide a 20480-byte raw stream or --self-test')
    b=read_n(a.raw,20480)
    packet=read_n(a.compare_packet,15872)if a.compare_packet else None
    r=READERS[a.reader](b,packet)
    emit(dict(reader=a.reader,raw=digest(b),packet=digest(r.packet),answers=[observe(r,q)for q in a.q or ALL]))
if __name__=='__main__':main()
