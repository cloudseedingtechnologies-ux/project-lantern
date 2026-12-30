"""Join independent packet constructions, meter caps and altered evidence."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import runpy,sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
mod=runpy.run_path(str(HERE/'trial.py'))
c,b,need,prep,review,sha,p,bill=(mod[k]for k in 'c b need prep review sha p bill'.split())
check=runpy.run_path(str(HERE.parent/'carry_review/checks.py'))
def main():
    independent=check['main']()
    need(independent==json.loads((HERE.parent/'carry_review/results.json').read_bytes()),'controls')
    rom,axis,direct,steps=check['tables']()
    need(c.make()==rom,'ROM')
    tests=Counter()
    def reject(label,f,*args):
        try:f(*args)
        except ValueError:
            tests[label]+=1
            return
        raise ValueError('unexpected acceptance '+label)
    def alter(x,i):
        return x[:i]+bytes([x[i]^1])+x[i+1:]
    reports=[]
    for key,mode,n in check['CASES']:
        rows,old,expected,ptr=check['fixture'](key,mode,n,axis,direct,steps)
        z,_=b.build(rows,b.make())
        need(old==z,'original packet')
        pk,info,boxes=prep(rows,z,rom)
        need(info['tails']==n,'select')
        if info['formula']!=mode:
            expected=check['fixture'](key,info['formula'],n,axis,direct,steps)[2]
        need(pk==expected,'tail fields')
        num=Counter();cuts=set();wide=peak=0
        for q in c.Q:
            ref=p.s.oracle.reference(rows,q)
            before=len(cuts)
            v=review(pk,rom,q,ref,boxes,cuts)
            num[v['outcome']]+=1
            wide=max(wide,v['units']['wide'])
            peak=max(peak,v['credits'])
            if len(cuts)==before:continue
            tests['cap_positive']+=1;tests['cap_negative']+=3
            for field in ('visits','trace','credits','words','units','negative','attempts','opens'):
                x=deepcopy(v)
                if field=='visits':x[field][-1]^=1
                if field=='trace':x[field][0]['fraction']+=1
                if field=='credits':x[field]+=1
                if field=='words':x[field]=() if v[field]else(1,2,3,4)
                if field=='units':x[field]['rom']+=1
                if field=='negative':x[field]={}
                if field=='attempts':x[field]+=1
                if field=='opens':x[field]=[42]
                reject('event_'+field,bill.verify,boxes[q],q,pk,x)
        indices=[506,507,509,6143,15871]
        if ptr:
            h,t=ptr[-1]
            indices.extend([h,h+9,h+10,t,t+4*info['width']-1])
        for j in indices:reject('wire',bill.R['layout'],rows,z,alter(pk,j),rom)
        reports.append(dict(n=n,bits=info['bits'],nominal=check['spec'](n)[1],route=info['route'],
                            original=sha(z),packet=sha(pk),tally=num,cuts=sorted(cuts),peak=peak,wide=wide))
    return dict(status='PASS',rom=sha(rom),counts=tests,independent=independent,report=reports)
if __name__=='__main__':
    print(json.dumps(main(),indent=2,sort_keys=True))
