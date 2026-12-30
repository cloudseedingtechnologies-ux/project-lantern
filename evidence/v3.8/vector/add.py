"""Single-core supplement. Only append a block after all 64 incumbent tickets."""
from pathlib import Path
import sys,struct,json,csv,io
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from bench import make,clock,wall,s,check,T,R
from evaluate import put
def run(codes,frames,rd,b):
    events=bytearray()
    for j,w in enumerate(frames):
        start=clock()
        a=[]
        for i in range(j*128,j*128+64):
            obj=s.ticket(rd,i,codes[i])
            a.append((obj,clock()-start))
        packet=(j,w,b(w))
        elapsed=clock()-start
        # Trace encoding occurs after release of the response.
        for obj,t in a:events+=struct.pack('<IQ',obj,t)
        events+=struct.pack('<HQ',packet[0],elapsed)+packet[2]
    return bytes(events)
def validate(trace,raw,codes,d):
    old=bytearray([255])*8192
    more=bytearray(old)
    i=0;all_words=bytearray()
    for j in range(64):
        prev=0
        for idx in range(j*128,j*128+64):
            u,t=struct.unpack_from('<IQ',trace,i);i+=12
            check(t>=prev and u==(idx<<18)|(codes[idx]<<4)|raw[codes[idx]],'prefix')
            if t<=d[idx]:old[idx]=more[idx]=u&15
            prev=t
        q,t=struct.unpack_from('<HQ',trace,i);i+=10
        ys=trace[i:i+128];i+=128
        check(len(ys)==128 and q==j and t>=prev,'block')
        for k,y in enumerate(ys,j*128):
            check(y==raw[codes[k]],'wrong result')
            if more[k]==255 and t<=d[k]:more[k]=y
        all_words.extend(ys)
    check(len(trace)==i and all(x==255 or x==y for x,y in zip(old,more)),'loss')
    check(s.estimator.truth(all_words)==s.estimator.truth(bytes(map(raw.__getitem__,codes))),'means')
    return dict(prior=len(old)-old.count(255),added=old.count(255)-more.count(255),lost=0,
          timely=len(more)-more.count(255),prefix=s.sha(old),serviced=s.sha(more),paired=s.sha(all_words),receipt=s.sha(trace))
def trial(record):
    raw=s.physics.truth()
    f=json.loads((R/'traces/calibration.json').read_bytes())['fee']
    folder=T/'append'
    results=[]
    for phase,seed in [('original',s.draw()['source']),('fresh',json.loads((T/'extra.json').read_bytes())['seed'])]:
        panels=list(s.physics.panels(seed));dd=[s.deadlines(c,seed,n,f)for n,c in panels]
        t0=wall();a=clock()
        rd=s.bank.make(raw,'switch');b=make(raw);t=clock()
        blocks=[[struct.pack('<128H',*c[k:k+128])for k in range(0,8192,128)]for n,c in panels];v=clock()
        if record:
            logs=[run(c,z,rd,b)for (n,c),z in zip(panels,blocks)]
        else:logs=[(folder/(phase+str(j)+'.bin')).read_bytes() for j in range(16)]
        w=clock()
        for j,((name,c),d,log)in enumerate(zip(panels,dd,logs)):
            check(b(blocks[j][0])==bytes(map(rd,c[:128])),'block')
            results.append(dict(phase=phase,panel=name,wire=s.sha(b''.join(blocks[j])),**validate(log,raw,c,d)))
        u=clock();t1=wall()
        if record:
            for j,log in enumerate(logs):s.makefile(folder/(phase+str(j)+'.bin'),log)
            s.makefile(folder/(phase+'.json'),json.dumps(dict(setup_ns=t-a,pack_ns=v-t,
               dispatch_and_log_ns=w-v,grade_ns=u-w,all_cpu_ns=u-a,wall_ns=t1-t0),indent=2).encode())
    put('append.csv',results,record)
    print('PASS shared prefix and all outcomes',len(results))
if __name__=='__main__':trial(sys.argv[1:]==['--record'])
