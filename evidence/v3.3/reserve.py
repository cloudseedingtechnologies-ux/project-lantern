"""Locally frozen second experiment. New arrival orders on the same archive."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import bounded as M,service as S
from archive33 import H,need,dump,inputs,store
import json,secrets
D=2048
def scheduler(method):
    def policy(ev,mode):
        # Additional 1 us per query debited to both arms for scheduling.
        w=int(mode[1:]);q=[];pages=groups=0
        for t,j in ev:
            p=1<<(j//32);g=1<<(j//256)
            if q:
                test=1+17*(len(q)+1) if method=='count' else 1+2*(len(q)+1)+7*(pages|p).bit_count()+8*(groups|g).bit_count()
                if t>=expire or t+test>q[0][0]+D:
                    yield min(t,expire),q
                    q=[];pages=groups=0
            q.append((t,j));pages|=p;groups|=g
            reserve=1+17*len(q) if method=='count' else 1+2*len(q)+7*pages.bit_count()+8*groups.bit_count()
            expire=q[0][0]+D-reserve
            need(t<=expire,'guard')
            if len(q)>w:yield t,q;q=[];pages=groups=0
        if q:yield q[-1][0],q
    return policy
def main():
    s=inputs()
    p=R/'follow.json'
    f={k:H((R/k).read_bytes()).hex()for k in ['bounded.py','combined.py','reserve.py','draw.json','frozen.json','FOLLOW.md','data/b0.bin']}
    if '--lock' in sys.argv:
        with p.open('xb')as h:h.write(dump(f))
        with (R/'arrival.json').open('xb')as h:h.write(dump(dict(parent=H(p.read_bytes()).hex(),seed=secrets.token_hex(32))))
        return
    seed=json.loads((R/'arrival.json').read_bytes())
    need(json.loads(p.read_bytes())==f and seed['parent']==H(p.read_bytes()).hex(),'follow-up lock')
    seed=bytes.fromhex(seed['seed'])
    raw=(R/'data/rows.bin').read_bytes()
    roots=json.loads((R/'data/roots.json').read_bytes())
    setup=(R/'data/b0.bin').read_bytes(),(bytes.fromhex(roots['b0']),H(raw)),raw
    out=[];pairs={}
    for rep in range(3):
        for name,ev in S.traces(H(seed+bytes([rep]))):
            for pol in ('packed','slot'):
                for method in ('count','distinct'):
                    d=M.test('firefly',s,name,ev,'0',pol,'t64',setup,plan=scheduler(method))
                    need(pairs.setdefault((rep,name),d['output'])==d['output'],'response')
                    if name!='overload':need(d['late']==0,'paced')
                    out.append(dict(repeat=rep,rule=method,**d))
    store('reserve.csv',S.table(out))
    print('PASS new arrival orders',len(out))
if __name__=='__main__':main()
