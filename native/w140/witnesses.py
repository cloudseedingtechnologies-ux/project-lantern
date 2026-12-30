"""Find all optimal extensions for the two 384_gpt24 misses after the scout."""
from experiment import *
os.chdir('vendor')
seen=0
for label,k,x,q in samples():
    if label!='384_gpt24':continue
    k,x=np.ascontiguousarray(k),np.ascontiguousarray(x)
    p=lib.seal(len(k),ptr(k),ptr(x));ck(p,label)
    try:
        for t,expected in [(.05,[0,6,8,8]),(.1,[0,6,6,8])]:
            scout=route(p,q,t,1/(1+t),6)[0]
            grid=route(p,q,t,.78,3)[0][12:]
            lut=np.array(list(itertools.product([0,4,6,8,12,16],repeat=4)))
            winners=lut[(grid==grid[grid>=0].min())&(lut>=scout[2:6]).all(1)]
            ck(winners.tolist()==[expected],'extension')
            print(label,t,scout[2:6],'can finish at',winners[0])
            seen+=1
    finally:
        lib.release(p)
ck(seen==2,'two cases')
