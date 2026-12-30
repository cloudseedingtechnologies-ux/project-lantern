"""Key-by-key comparison and exact numerical inequalities for the note."""
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
import sys,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lift as j, lantern as le
need=le.require
def proofs():
    out=[]
    for T,g,k,threshold in ((2,4,4,34),(2,2,4,9),(2,1,4,3),(1,16,0,3)):
        a,b=j.constants(T,g,4)
        ell=(a+k*b)*(1+le.poly_data[T,6][1])*le.exp_bound(F(g,16))[1]
        rho=F(1,128)
        need(0<=ell<1 and 99**2*ell**2/(1-ell**2)<=(9-110*rho)**2*F(threshold,100)**2,'regime')
        out.append(dict(T=T,g=g,max_mixed_mass=k,min_mu_in_percent_of_V=threshold,
                        c_upper_units_1e9=-((-10**9*ell)//1)))
    l=F(70867576499062,10**15)
    need(2*l/(1+l*l)>F(14,100),'cubic obstruction')
    need(le.exp_bound(F(277,100))[1]<16,'log256>5.54')
    return out
def audit(base):
    table={}
    for name in ['receipts','explore','energy','lift','transfer','directional']:
        lines=base/(name+'.jsonl')
        result=json.loads((base/(('results' if name=='receipts' else name)+'.json')).read_text())
        need(result['receipt_sha256']==hashlib.sha256(lines.read_bytes()).hexdigest(),'digest')
        seen=set()
        for line in lines.read_text().splitlines():
            row=json.loads(line)
            if len(row)==6 or name=='receipts':row=['initial']+row
            if name=='receipts':row.pop(-2)
            key=tuple(row[:-1])
            need(len(key)==6 and key not in seen,'key');seen.add(key)
            entry=table.setdefault(key,{})
            need(not entry.keys() & row[-1].keys(),'overlap')
            entry.update(row[-1])
    need(len(table)==1728,'count')
    out={}
    for route in ['initial','plain','two_cell']:
        block=[(k,t) for k,t in table.items() if k[0]==route]
        need(len(block)==(864 if route=='initial' else 432),'route')
        diffs=Counter();summary={}
        for key,t in block:
            for l in ['63','64','66']:
                a,b=t['j'+l],t['d'+l]
                need(a[1:]==b[1:] and a[0]<=b[0],'fixed vector nesting')
            if route=='initial':
                for a,b in [('gram5','e63'),('gram5','s64'),('gram5','e64')]:
                    diffs[a+' to '+b+' '+str(t[a][0])+str(t[b][0])]+=1
            for name,v in t.items():
                ok,truth,bound,vec=v
                need(len(bytes.fromhex(vec))==128 and truth in (-1,1) and ok in (0,1),'record')
                need(not ok or truth==1 or name=='unsafe','bad delivery')
                stats=summary.setdefault(name,Counter())
                stats['eligible']+=1;stats['accepted']+=ok;stats['accurate']+=(truth==1)
                stats['accurate_defer']+=(not ok and truth==1)
                stats['incorrect_accept']+=(ok and truth!=1)
                if ok and name!='unsafe':
                    stats['peak_error_upper_ppb']=max(stats['peak_error_upper_ppb'],bound)
            for a,b in [('j64','d64'),('e64','d64'),('d64','d66')]:
                diffs[a+' to '+b+' '+str(t[a][0])+str(t[b][0])]+=1
        out[route]=dict(transitions=diffs,summary=summary)
    return dict(joined=out,regimes=proofs())
if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),sort_keys=True,indent=2))
