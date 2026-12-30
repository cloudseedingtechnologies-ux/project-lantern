"""Exploratory nested-prefix stress. All thresholds and horizons reuse the same underlying measurements."""
import sys,json,lzma
from pathlib import Path
from itertools import accumulate
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from selector import BUDGET,admit,early,BANK,RAW,FEE,HIST,PROBE_FEE,GUARD
from collect import pinned,need
def run(B,z,x):
    n=base=chg=weight=0
    regret=[0]*545
    actual=[0]*545
    oracle=[0]*545
    alternative=[0]*545
    reads=[0]*545
    bytes_base=[0]*545
    signs=[0]*545
    wrong=[0]*545
    miss=[0]*545
    stop=[0]*545
    all_cost=all_read=all_extra=all_sign=all_stops=all_hits=affected=0
    for k,d in sorted(z.items()):
        j,m,p,h=d['J'],d['M'],d['P'],d['H'];a=d['eligible'];short=x[k]['prefix']
        yes=admit(j,m,p,h,B)
        affected+=yes!=admit(j,m,p,h,BUDGET)
        first=(h>=512 and early(*short,h,B))
        need(not first or not yes,'safe')
        n+=h==544
        s=d['seal'];o=FEE+BANK
        rb=d['reads'];ro=RAW
        word=0
        for i,t in enumerate(d['calls'],1):
            s+=t[3]+t[6]
            rb+=t[4]
            word+=t[7]
            if a:o+=t[8];ro+=t[9]
            if h!=544:continue
            active=admit(j,m,p,i,B)
            reject=(i>=512 and early(*short,i,B))
            need(not reject or not active,'prefix')
            stop[i]+=reject
            raw=o if active else s
            fair=min(o,s)if a else s
            oracle[i]+=fair
            regret[i]+=raw-fair
            actual[i]+=raw+HIST+(0 if active else FEE)
            alternative[i]+=raw+HIST+(0 if active else FEE)+GUARD+PROBE_FEE*(i>=512)-(HIST+FEE)*reject
            reads[i]+=(ro if active else rb+RAW)+3072*(i>=512)-RAW*reject
            bytes_base[i]+=rb
            signs[i]+=0 if active else word
            wrong[i]+=active and o>s
            miss[i]+=a and not active and o<s
        all_hits+=yes
        all_stops+=first
        all_cost+=(o if yes else s+FEE)+HIST
        all_read+=(ro if yes else rb+RAW)+3072*(h>=512)-RAW*first
        all_extra+=GUARD+PROBE_FEE*(h>=512)-(HIST+FEE)*first
        all_sign+=0 if yes else word
    need(n==113,'full address sets')
    def sample(i):
        return dict(H=i,optimistic=oracle[i],regret=regret[i],simple=actual[i],shortCircuit=alternative[i],
                    costlierOrbit=wrong[i],costlierSplit=miss[i],screenStops=stop[i],logicalReads=reads[i],
                    rawSignedReads=bytes_base[i],wrongNumbers=signs[i])
    return dict(B=B,observed125=dict(changesVersusInitial=affected,projected=all_hits,forecast=all_cost,
                    shortCircuit=all_cost+all_extra,shortCircuitReads=all_read,rejectedByPrefix=all_stops,wrongNumbers=all_sign),
                prefixStudy113=dict(costlierOrbit=sum(wrong),costlierSplit=sum(miss),maxWrongNumbers=max(signs),
                    horizons=544,regretSum=sum(regret),meanRegretFloor=sum(regret)//544,
                    worst=sample(regret.index(max(regret)) if max(regret) else 1),
                    check=[sample(i) for i in (64,256,544)]))
def main():
    z=json.loads(lzma.decompress(pinned(D/'events.json.xz','30d1d90cccf10da622c7ff925a48de0e49bcc79c8919d1bfe47394433d30da6b')))
    x=json.loads((D/'dispatch.json').read_bytes())
    thresholds=sorted(set([0,16384,32768,40960,45056,49152,53248,55296,57344,59392,61440,65536,73728,
                            81920,98304,131072,262144]+[544*i for i in (90,95,96,97,98,100,102,104,110,112)]))
    print(json.dumps([run(B,z,x)for B in thresholds],sort_keys=True,indent=2))
if __name__=='__main__':main()
