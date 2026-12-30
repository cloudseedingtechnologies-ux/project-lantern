"""Post-draw independent suffix recurrence, adversarial decision check and clock reduction."""
import hashlib,sys,csv,json,struct,collections
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import times,lanecode as L,replay
def need(x): 
    if not x:raise ValueError('validation')
def H(b):return hashlib.sha256(b).digest()
def data(name):return list(csv.DictReader((P/name).read_text().splitlines()))
def opt(words,aligned):
    # Work from the right, directly price every interval from all of its words.
    p=[16383-(w&32767) if w>=32768 else 16384+w for w in words]
    z={32:0}
    for i in reversed(range(32)):
        choices=[]
        for j in range(i+1,33):
            n=j-i
            if aligned and (n&(n-1) or i%n):continue
            steps=[p[t]-p[t-1]for t in range(i+1,j)]
            k=next(k for k in range(16)if k==15 or all(-2**k<=2*u<2**k for u in steps))
            choices.append(3+((j-i-1)*k+7)//8+z[j])
        z[i]=min(choices)
    return z[0]
def main():
    replay.seed()
    costs=data('costs.csv');calls=data('calls.csv')
    p={(x['name'],int(x['q'])):(x['result'],tuple(int(s,16)for s in x['words'].split()))for x in calls}
    need(len(p)==len(calls)==3072)
    saved=(P/'frames.bin').read_bytes()
    t=0;prices=0;cross=collections.defaultdict(dict)
    for line in costs:
        n=int.from_bytes(saved[t:t+2],'little')
        need(n==int(line['any']))
        b=saved[t+2:t+2+n];t+=2+n
        tag=H(b'EE34-SCALARDuetLocal'+bytes.fromhex(line['raw']+line['packet']))
        need(b[8:40]==tag and H(b[:-32])==b[-32:])
        order=list(range(-16,0))+list(range(1,17))
        rows=[p[line['name'],q]for q in order]
        need(L.parse(tag,b[:-32],b[-32:])==rows)
        for q,(r,v)in zip(order,rows):cross[v].setdefault(r,[line['name'],q])
        for arm in ('dyad','any'):
            c=76+sum(opt(v,arm=='dyad')for v in zip(*(w for _,w in rows)))
            need(int(line[arm])==min(c,int(line['uniform'])))
            prices+=4
    need(t==len(saved)==16081 and prices==768)
    twins=[dict(words=' '.join('%04x'%w for w in x),**obs) for x,obs in cross.items()if len(obs)>1]
    need(len(twins)==7)
    # Keep identical nearest words while changing a single verdict on all 7 cross-verdict tuples.
    for e in twins:
        wr=tuple(int(x,16)for x in e['words'].split())
        for policy in ('flat','uniform','dyad','any'):
            src=[('YES'if j!=3 else'IMPOSSIBLE',wr)for j in range(32)]
            frame,d,_=L.frame(bytes(32),bytes(32),'DuetLocal',src,policy)
            need(L.parse(frame[8:40],frame,d)==src)
            other,rd,_=L.frame(bytes(32),bytes(32),'DuetLocal',[('YES',wr)]*32,policy)
            need(other!=frame and rd!=d)
    return dict(independent_lane_costs=prices,twins=twins,opposite_checks=28,
                frames=len(costs),time_medians_ns=times.reduction(data('timings.csv')))
if __name__=='__main__':
    b=(json.dumps(main(),sort_keys=True,indent=2)+'\n').encode()
    if sys.argv[1:]==['--create']:
        with (P/'audit.json').open('xb')as w:w.write(b)
    need((P/'audit.json').read_bytes()==b)
    print('PASS paired independent lane audit',H(b).hex())
