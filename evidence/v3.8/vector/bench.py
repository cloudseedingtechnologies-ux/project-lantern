"""Paired classification of 128 inputs by three 256-byte translation tables."""
from pathlib import Path
import sys,struct,hashlib,time,json,csv,itertools
R=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R))
import service as s
T=R/'vector'
check=s.check
clock=time.thread_time_ns
wall=time.perf_counter_ns
M=('block','switch','direct')
def make(raw):
    check(s.sha(raw)==s.bank.PIN,'bank')
    a,b=s.bank.masks()
    lo=bytes(a[i&127]^b[i>>7] for i in range(256))
    hi=bytes(b[2*i] for i in range(64))+bytes(192)
    cross=bytearray([255])*256
    for k,y in enumerate(raw):
        j=lo[k&255]^hi[k>>8]
        check(cross[j] in (255,y),'merge')
        cross[j]=y
    check(255 not in cross,'dictionary')
    z=bytes(cross)
    bad=int.from_bytes(b'\xc0'*128,'little')
    def block(wire):
        if type(wire)!=bytes or len(wire)!=256:raise ValueError('length')
        high=wire[1::2]
        if int.from_bytes(high,'little')&bad:raise ValueError('address')
        t=int.from_bytes(wire[::2].translate(lo),'little')^int.from_bytes(high.translate(hi),'little')
        return t.to_bytes(128,'little').translate(z)
    return block
def run(read,m,frames):
    results=[]
    if m=='block':
        for i,wire in enumerate(frames):
            a=clock()
            packet=(i,wire,read(wire))
            results.append((clock()-a,packet))
    else:
        for i,wire in enumerate(frames):
            a=clock()
            packet=(i,wire,bytes(map(read,struct.unpack('<128H',wire))))
            results.append((clock()-a,packet))
    return results
def prep(seed,fee):
    a=clock();shots=list(s.physics.panels(seed));b=clock()
    frames=[struct.pack('<128H',*c[j:j+128]) for _,c in shots for j in range(0,8192,128)]
    u=clock()
    due=[t for name,c in shots for t in s.deadlines(c,seed,name,fee)]
    return frames,due,b-a,u-b
def incumbent():
    p=s.draw()['source']
    fee=json.loads((R/'traces/calibration.json').read_bytes())['fee']
    raw=s.physics.truth()
    prior=[]
    for j,(name,c) in enumerate(s.physics.panels(p)):
        d=s.deadlines(c,p,name,fee)
        vec=[s.observed((R/'traces'/(m+str(j)+'.bin')).read_bytes(),raw,c,d,m)[0] for m in s.MODES]
        prior.extend(any(v!=255 for v in pair) for pair in zip(*vec))
    return prior
def control(raw):
    rd=make(raw)
    for j in range(0,16384,128):check(rd(struct.pack('<128H',*range(j,j+128)))==raw[j:j+128],'all')
    for w in [b'',bytes(255),bytes(257),bytes(254)+b'\0@',b'\0\x80'+bytes(254)]:
        try:rd(w)
        except ValueError:continue
        raise ValueError('control')
def main():
    measure=sys.argv[1:]==['--measure']
    path=T/'record'
    if measure:path.mkdir()
    raw=s.physics.truth()
    control(raw)
    p=json.loads((T/'extra.json').read_bytes())
    check(s.sha((T/'lock.sha256').read_bytes())==p['pin'],'freeze')
    source=s.draw()['source'];check(source!=p['seed'],'seed')
    fee=json.loads((R/'traces/calibration.json').read_bytes())['fee']
    old=incumbent()
    timing=[]
    if not measure:timing=list(csv.DictReader((path/'costs.csv').read_text().splitlines()))
    stats=[];k=0
    for phase,seed in [('original',source),('fresh',p['seed'])]:
        frames,due,gen,encode=prep(seed,fee)
        inputs=s.sha(b''.join(frames))
        expected=[bytes(map(raw.__getitem__,struct.unpack('<128H',v)))for v in frames]
        first={}
        for rep in range(9):
            for m in M[rep%3:]+M[:rep%3]:
                cost=path/(phase+str(rep)+m+'.bin')
                if measure:
                    t=wall();a=clock()
                    read=make(raw) if m=='block' else s.bank.make(raw,m)
                    b=clock();records=run(read,m,frames);c=clock()
                    times=[elapsed for elapsed,z in records]
                    output=[r for elapsed,(i,v,r) in records]
                    check(output==expected and all((i==j and v is frames[j])for j,(_,(i,v,r))in enumerate(records)),'bind')
                    h=s.sha(b''.join(output))
                    data=struct.pack('<1024Q',*times)
                    y=clock();w=wall()
                    s.makefile(cost,data)
                    timing.append(dict(phase=phase,round=rep,reader=m,generate_ns=gen,wire_ns=encode,
                      setup_ns=b-a,dispatch_ns=c-b,validation_ns=y-c,total_ns=y-a,wall_ns=w-t,source=inputs,results=h,trace=s.sha(data)))
                else:
                    read=make(raw) if m=='block' else s.bank.make(raw,m)
                    output=[r for _,(i,v,r) in run(read,m,frames)]
                    h=s.sha(b''.join(output))
                    check(output==expected,'replay')
                    times=struct.unpack('<1024Q',cost.read_bytes())
                row=timing[k];k+=1
                check([row['phase'],int(row['round']),row['reader'],row['source'],row['results'],row['trace']]==
                     [phase,rep,m,inputs,h,s.sha(cost.read_bytes())],'cost identity')
                ok=bytes(int(times[i//128]<=d)for i,d in enumerate(due))
                if rep==0:first[m]=ok
                stats.append(dict(phase=phase,round=rep,reader=m,served=sum(ok),late=len(ok)-sum(ok),
                  missed_old_union=sum(x and not y for x,y in zip(old,ok)) if phase=='original' else '',
                  lost_vs_paired_direct=0,visibility=s.sha(ok),worst_ns=max(times)))
            for row in stats[-3:]:
                other=struct.unpack('<1024Q',(path/(phase+str(rep)+row['reader']+'.bin')).read_bytes())
                direct=struct.unpack('<1024Q',(path/(phase+str(rep)+'direct.bin')).read_bytes())
                row['lost_vs_paired_direct']=sum(direct[i//128]<=d<other[i//128] for i,d in enumerate(due))
    for name,rows in [('costs',timing),('score',stats)]:
        f=path/(name+'.csv')
        if measure:
            with f.open('x')as stream:
                w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
        check(list(csv.DictReader(f.read_text().splitlines()))==[{k:str(v)for k,v in row.items()} for row in rows],name)
    print('PASS block, cost and visibility bindings',k,sum(old))
if __name__=='__main__':main()
