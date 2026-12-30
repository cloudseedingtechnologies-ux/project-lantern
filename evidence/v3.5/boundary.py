"""Auxiliary stress tests after the draw. No rows in these checks count as new answers."""
import hashlib,csv,json,runpy,sys,struct
from pathlib import Path
R=Path(__file__).resolve().parent
A=runpy.run_path(str(R/'serve.py'));B=runpy.run_path(str(R/'paid.py'))
need=A['need'];H=A['H'];C=A['C']
def rows(tag):return list(csv.DictReader((R/tag).read_text().splitlines()))
def main():
    clocks=runpy.run_path(str(R/'paid_review/clock.py'))['run']
    panels=['dev','new1','new2','new3'];answers=[]
    opened=[]
    for p in panels:
        gen,src,gr=A['slots'](p);store=A['compact'](p,gen)
        pin=store[1];opening=A['bill'](len(store[0])+64)
        top,_=A['directory'](src,gen)
        # The containing release authenticates the archived explicit directory.
        # This checks the one top digest modeled in each external setup.
        expected=H((R/'results'/(p+'.top')).read_bytes())
        need(H(top)==expected and H(top[:-1]+bytes([top[-1]^1]))!=expected,'top')
        d=next(x for x in rows('results/delivery.csv')if x['trace']=='flood'and x['panel']==p)
        k=int(d['protected_answers']);n=int(d['protected_exclusions'])
        a=gr['flood']
        need([int(v['t']) for v in a]==list(range(0,6144,2)),'gap2')
        too=max(j for j in range(3073)if opening+3*j+(j+31)//32<=8190)
        need(too==int(next(v['upper_by_last_deadline']for v in rows('paid_review/flood.csv')if v['panel']==p and v['fixed']=='1')),'bound')
        opened.append(dict(panel=p,expected_directory=expected.hex(),old_yes=k,old_no=n,three_tick_max=too,
                      unavoidable_yes_losses=max(0,k-too),unavoidable_decision_losses=max(0,k+n-too)))
    need([u['unavoidable_yes_losses']for u in opened]==[0,0,19,0],'necessary losses')
    # Additional timing patterns include simultaneous readiness at dispatch,
    # long waits with timer wrap, a short final group and a full drain.
    gen,src,gr=A['slots']('new3');store=A['compact']('new3',gen)
    for test in range(4):
        ev=[];t=0
        for i in range(3072):
            if i:
                t+=([2,128,2 if i%63 else 65542,2+(i*17)%9][test])
            ev.append((t,(i*37+4)%3072))
        for fee in (0,4):
            if fee:c,log=B['run'](store,gen,ev)
            else:c,log=A['resident'](store,gen,ev,'cold')
            digest=hashlib.sha256();mx=0
            for i,(t,x) in enumerate(ev):
                s,f,e,w=log[i]
                need(e==0 and t<s<f<=t+2048,'timing')
                need(A['W']._slot(*C['get'](store[0],x)[0])==w,'binding')
                digest.update(struct.pack('>II',s,f));mx=max(mx,f-t)
            ref,stats=clocks([t for t,_ in ev],c['startup'],lambda:None,1+fee)
            need(digest.hexdigest()==ref,'clock')
            answers.append(dict(pattern=test,fee=fee,max_delay=mx,queue=c['qpeak'],clock=ref))
    data=(json.dumps(dict(necessary=opened,stress=answers),sort_keys=True,indent=2)+'\n').encode()
    A['emit']('boundary.json',data)
    print('PASS',len(answers),'auxiliary stress runs')
if __name__=='__main__':main()
