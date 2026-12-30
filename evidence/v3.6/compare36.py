"""Exact archived 32-wide dispatch on the fresh original arrival stream."""
from pathlib import Path
import sys,struct,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
def main():
    out=[]
    for p in D['NEW']:
        b,g,k,truth=source(p);events=D['trace'](p,'main80')
        c,outcomes=A['resident']((b,k),g,events,'cold')
        prod=next(v for v in read('results/schedules.csv')if v['panel']==p and v['profile']=='main80')
        need(int(prod['served'])==len(events) and int(prod['late'])==0,'reader')
        digest=hashlib.sha256();new=hashlib.sha256();order=hashlib.sha256()
        mask=bytearray(len(events)//8);gained=bytearray()
        old_y=old_n=add_y=add_n=0
        for i,(t,x)in enumerate(events):
            s,f,r,w=outcomes[i];v=truth[x]
            y=v[0]=='YES';word=W._slot(*v)
            order.update(struct.pack('>IH',t,x))
            digest.update(struct.pack('>IHIIBQ',t,x,s,f,r,w))
            new.update(struct.pack('>IBQ',i,0,word))
            if r!=1:need(w==word,'disagreement')
            if not r:
                need(f<=t+2048,'deadline')
                old_y+=int(y);old_n+=int(not y);mask[i//8]|=1<<(i%8)
            else:
                add_y+=int(y);add_n+=int(not y)
                if y:gained.extend(struct.pack('>IIH',i,t,x))
        need(order.hexdigest()==prod['order'] and new.hexdigest()==prod['outcomes'],'new binding')
        need(old_y+add_y==int(prod['YES']) and old_n+add_n==int(prod['excluded']),'score')
        need((R/'results'/(p+'-prior-mask.bin')).read_bytes()==mask,'mask')
        refused=sum(r==1 for s,f,r,w in outcomes.values())
        late=sum(r==2 for s,f,r,w in outcomes.values())
        need(refused+late==add_n+add_y and late==0,'refused')
        out.append(dict(panel=p,offered=len(events),v35_yes=old_y,v35_no=old_n,v35_overflow=refused,v35_late=late,
                 new_yes=add_y,new_no=add_n,v36_yes=int(prod['YES']),v36_no=int(prod['excluded']),
                 lost=0,old_ledger=digest.hexdigest(),new_ledger=new.hexdigest(),
                 gain_ids=H(gained).hex(),order=order.hexdigest()))
        del outcomes
        print(p,old_y,old_n,add_y,add_n,flush=True)
    for h,row in zip(read('history/first-comparison.csv'),out):
        need(all(h[k]==str(row[k])for k in h if k!='v35_overflow'),'unchanged')
    tab('final-comparison.csv',out)
if __name__=='__main__':main()
