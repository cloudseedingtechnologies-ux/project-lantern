"""Reconstruct, verify and grade the retrospective boundary diagnostic.
Run from the addendum as python3 -IBS inspect_edges.py BASE_DIR NEW_DIR.
"""
from pathlib import Path
import json,sys,os,lzma,runpy,math,csv,io
from collections import Counter
from hashlib import sha256
os.umask(0o077)
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path[:0]=list(map(str,(HERE,BASE/'example',BASE/'scripts',BASE/'post')))
import check as audit
from check import trial,series,expanded,centered,digest,need
import directed,moment
g=runpy.run_path(str(BASE/'challenge5/blind.py'))
im=(BASE/'scripts/series.bin').read_bytes()
need(im==series.provision()==moment.provision(),'image')
source=lambda p:p.read_text().split('from series import',1)[1]
v=source(HERE/'moment.py')
old=source(BASE/'post/expanded.py')
need(v.split('def certificate')[0]==old.split('def certificate')[0] and
     v.split('def decide')[1]==old.split('def decide')[1],'changed routing or verdict logic')
def save(p,data):
    with p.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    need(p.read_bytes()==data,'reread')
class Fixed:
    def sign(self):return 1
    def shuffle(self,v):pass
def edge(i,e,delta):
    a=((1<<(e-1))//12+1)|1
    need((12*a).bit_length()==e and (12*(a-2)).bit_length()==e-1,'edge')
    a+=delta
    r=[2*x for x in g['evaluate'](g['shaped'](4,i),a,149)]
    h=[80<<144]*7
    d=[99*x for x in h]
    z=[2]*10+[0]*54
    v=[4000*x+y for x,y in zip(g['mul'](h,h),r,strict=True)]
    f=g['factor'](v,sum(h))
    need(len(f)<=64,'lane count')
    f.extend([[0]*7 for _ in range(64-len(f))])
    lanes=[[100*x*y+w for y,w in zip(h,row)] for x,row in zip(z,f)]
    t,data=g['emit'](a,d,lanes,Fixed())
    bank=trial.stream.build(data)
    poly=audit.margin(bank,t,z)
    need(poly==[-99*x for x in r],'margin identity')
    return t,data,poly
def unbounded(poly,a,k,m):
    # Literal m! * (2^k)^m times each node's full Taylor sum, with exact integers.
    scale=math.factorial(m)
    weights=[(scale//math.factorial(i))<<(k*(m-i)) for i in range(m+1)]
    x=sum(c*sum(w*(a*j)**i for i,w in enumerate(weights)) for j,c in enumerate(poly))
    omitted=sum(abs(c)*(a*j)**(m+1) for j,c in enumerate(poly))
    charge=omitted//(1<<(m.bit_length()-1))
    old=sum(map(abs,poly))<<((m+1)*(12*a).bit_length()-(m.bit_length()-1))
    bound=1<<2250
    y=x<<k
    need(charge<=old<bound<<k,'radius order')
    vote=audit.sign(y,charge)
    if vote:
        # Geometric ratio of the omitted terms. Includes every term in the tail.
        need(abs(y)*(m+1)*(((m+2)<<k)-12*a)>omitted*((m+2)<<k),'tail')
    need((not audit.sign(y,old)) or audit.sign(y,old)==vote,'lost coarse vote')
    return (a,k,max(-bound,min(bound,x)),charge,vote)
def grade(bank,t,code,verdict,poly):
    d={key:module.decide(bank,t,im) for key,module in
        [('series',series),('expanded',expanded),('centered',centered),('moment',moment)]}
    result={}
    for key,r in d.items():
        need(trial.words(r[0])==code and r[1] in (verdict,'HOLD'),key+' result')
        result[key]=r[1]
        result[key+'_rule']=r[8]
        result[key+'_vote']='bypass' if r[-1] is None else r[-1][-1]
    old,new=d['expanded'],d['moment']
    need(old[0]==new[0] and old[2:8]==new[2:8] and old[9]==new[9],'same field')
    need(old[1]=='HOLD' or old[1]==new[1],'loss')
    if old[-1] is None:
        need(old==new,'bypass')
        return result
    a,k,clipped,old_radius,initial=old[-1]
    m=max(j for j in (40,48,64,80) if j*(12*a).bit_length()<=1640)
    need(list(new[6])==poly and new[-1]==unbounded(poly,a,k,m),'direct independent sum')
    need(initial in (0,new[-1][-1]) and new[-1][3]<=old_radius,'old certificate')
    need((not new[-1][-1]) or verdict==('YES' if new[-1][-1]>0 else 'NO'),'vote truth')
    result.update(degree=m,charged_bits=old_radius.bit_length(),moment_bits=new[-1][3].bit_length())
    return result
def lines(data):
    return b''.join(trial.js(row)+b'\n' for row in data)
def table(data):
    q=io.StringIO()
    csvout=csv.DictWriter(q,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n')
    csvout.writeheader()
    csvout.writerows(data)
    return q.getvalue().encode()
def summarize(data):
    def counts(f):return Counter(r[f] for r in data)
    return dict(count=len(data),methods={f:counts(f) for f in ('series','expanded','centered','moment')},
          expanded_moment=Counter(r['expanded']+'_'+r['moment'] for r in data),
          centered_moment=Counter(r['centered']+'_'+r['moment'] for r in data),
          gained_votes=sum(r['expanded_vote']==0 and r['moment_vote'] in (-1,1) for r in data))
def main(dest):
    dest.mkdir(mode=0o700)
    probe=[]
    failed=[]
    unique=set()
    truth=[]
    for i in range(8):
        for e in range(35,42):
            for delta in (-2,0,2):
                try:
                    t,rows,poly=edge(i,e,delta)
                except (AssertionError,ValueError) as ex:
                    failed.append([i,e,delta,str(ex)])
                    continue
                record=[]
                for tick,physical in ((t,rows),(-t,[[x,6-j,w,c] for x,j,w,c in rows])):
                    key=trial.key(tick,physical)
                    need(key not in unique,'duplicate')
                    unique.add(key)
                    code,ties,category,data,_=directed.solve(tick,physical)
                    need(ties==0 and category=='strict' and code=='0002'*10+'0000'*54,'strict truth')
                    gap=directed.bracket(data)
                    record.append([key,tick,code,ties,category,gap])
                    truth.append(record[-1])
                need(record[0][2:]==record[1][2:],'reflection')
                probe.append([i,e,delta,t,rows,poly,record])
    save(dest/'physical.jsonl.xz',lzma.compress(lines(probe),preset=4))
    save(dest/'reference.jsonl',lines(truth))
    results=[]
    for i,e,delta,t,rows,poly,rec in probe:
        bank=trial.stream.build(rows)
        r=grade(bank,t,rec[0][2],'YES',poly)
        b=trial.stream.build([[x,6-j,w,c] for x,j,w,c in rows])
        need(b==bank[::-1] and grade(b,-t,rec[1][2],'YES',poly)==r,'reflection methods')
        m=r['degree']
        direct=audit.moment_orders(poly,t,149,0,[m,m+1])
        shifted=audit.moment_orders(poly,t,149,6,[m])
        need(direct[m]['vote']==r['expanded_vote'],'matched degree')
        results.append(dict(shape=i,upper_bits=e,delta=delta,tick=t,rows=len(rows),
           tokens=sum(z[3] for z in rows),key=rec[0][0],reflected_key=rec[1][0],
           gap_exponent=rec[0][-1],**r,center_same_order=shifted[m]['vote'],
           center_loose=shifted[m]['looser'],extra_direct=direct[m+1]['vote'],
           extra_in_schedule=direct[m+1]['schedule_ok']))
    save(dest/'edges.csv',table(results))
    # Re-evaluate all E inputs. Check the saved frozen words, verdicts and rules.
    orig=[]
    for x,y,z in zip(audit.rows('inputs'),audit.rows('raw'),audit.rows('truth'),strict=True):
        key,group,i,t,data,o=x
        bank=trial.stream.build(data)
        need(key==y[0]==z[0]==trial.key(t,data) and o==z[1]==trial.oriented(t,bank),'E identity')
        g=z[2]
        code=trial.words(g['words'])
        verdict='YES' if g['feasible'] else 'NO'
        poly=audit.margin(bank,t,g['words'])
        r=grade(bank,t,code,verdict,poly)
        for name in ('series','centered'):
            need(y[1][name][0:2]==[code,r[name]] and y[1][name][8]==r[name+'_rule'],'E reproduction')
        orig.append(dict(key=key,t=t,group=group,serial=i,**r))
    save(dest/'E.csv',table(orig))
    need(not (unique & {r['key'] for r in orig}),'overlap')
    m=dict(status='PASS',scope='Retrospective choices, inclusive 1/10. Independent reference prior to new edge decisions.',
        failed_constructions=failed,original_E=summarize(orig),edges=summarize(results),
        delta={str(z):summarize([r for r in results if r['delta']==z]) for z in (-2,0,2)},
        reflected_controls=len(results),strict_nearest=True,paired_keys=len(unique),
        comparisons=Counter(str((r['expanded_vote'],r['center_loose'],r['center_same_order'],r['extra_direct'],
                               r['extra_in_schedule'],r['moment_vote'])) for r in results),
        files={x.name:digest(x.read_bytes()) for x in sorted(dest.iterdir())})
    need(len(results)+len(failed)==168 and len(orig)==768,'grid')
    save(dest/'summary.json',(json.dumps(m,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(m,sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[2]).resolve())
