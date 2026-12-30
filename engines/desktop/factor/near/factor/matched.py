"""Ablation. Apply the identical short proof to the older 330-bit Shelf32 fields."""
from pathlib import Path
import os,sys,types,ast
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from evaluate import factor,grades,need,load,fmt,truth,physical,digest,packhashes,put,dump
from grade_duo import Access,recount,read
from factor import meter,duo
import csv,json,lzma,struct
from collections import Counter
import factor_ref
from compare import machine
import qualify

def specialize(path):
    tree=ast.parse(path.read_text())
    for n in ast.walk(tree):
        if isinstance(n,ast.Constant)and type(n.value)is int:
            if n.value==498:n.value=330
            elif n.value==497:n.value=329
    return tree

def gates():
    tree=specialize(H/'kernels.py')
    for i,node in enumerate(tree.body):
        if isinstance(node,ast.FunctionDef):tree.body[i]=meter.Instrument().visit(node)
    short=compile(ast.fix_missing_locations(tree),'shelf_gate','exec')
    g=vars(factor).copy()
    g['SHORT']=short
    f=specialize(H/'factor.py')
    f.body=[n for n in f.body if isinstance(n,ast.FunctionDef) and n.name=='gate']
    exec(compile(f,'shelf_call','exec'),g)
    independent={}
    exec(compile(specialize(Path(factor_ref.__file__)),'shelf_review','exec'),independent)
    return g['gate'],independent['audit']
vote,review=gates()

def query(packet,rom,q,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'cap')
    need(len(packet)==15872,'packet')
    i=duo.TICKS.index(q)
    a=1+i//3
    page=packet[512*(a-1):512*a]
    start=170*(i%3)
    mask,marked=page[start:start+2]
    need(marked in (0,1)and mask<=15,'slot')
    xs=tuple(int.from_bytes(page[j:j+42],'little',signed=True)for j in range(start+2,start+170,42))
    return vote(xs,330 if marked else 102,mask,cap,rom,a)

def run(src,prior,dst):
    dst.mkdir(mode=0o700)
    z,seal,orig=machine(True)
    old=(r for r in load(prior/'ledger.csv')if r['method']=='Shelf32')
    rows=[];c=Counter()
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as events:
        for p,n,fam,m,raw,qs,_ in read(src):
            h=digest(raw)
            tree=seal('Shelf32',raw)
            ph=digest(tree)
            view=recount.beam_ref.layout(raw,tree,recount.table('extended'),'Shelf32')
            grp={}
            for k,*v in struct.iter_unpack('<5h',raw):
                u=grp.setdefault(k,[0]*5)
                for i,x in enumerate([1,*v]):u[i]+=x
            for q in qs:
                access=Access(tree)
                event=query(access,b'',q)
                box=view[q];i=duo.TICKS.index(q)
                need(access.pages==[i//3+1],'page')
                entry=dict(panel=p,name=n,family=fam,raw=h,method='Factor330',tree=ph,q=q)
                line=dump(dict(**entry,event=event))
                e=json.loads(line)['event']
                need(review(box,e,1+i//3),'review')
                price=e['credits']
                need(query(tree,b'',q,price)==event,'exact')
                for cap in (price-1,0):
                    bad=query(tree,b'',q,cap)
                    need(bad['denied']and bad['credits']<=cap and bad['outcome']==bad['status']=='HOLD'and not bad['words'],'denial')
                r=next(old)
                need(all(str(v)==r[k] for k,v in entry.items()if k!='method'),'matched')
                u=orig('Shelf32',tree,q)
                result=e['outcome'];words=fmt(e['words'])
                need((result,words)==(u['outcome'],fmt(u['words']))==(r['result'],r['words']),'prior')
                ref=truth.reference(raw,q)
                other=physical.Truth(grp,q)
                qualify.last.check_box(box,ref,other)
                other.normalized(u['trace'][0])
                need(r['nearest']==fmt(ref.closest)==fmt(other.closest)and
                    r['feasible']==ref.feasibility==('POSSIBLE'if other.feasible else'IMPOSSIBLE'),'truth')
                other.record(r,e)
                if result=='YES':need(ref.check(e['words'])[0]=='PASS','accuracy')
                if result=='IMPOSSIBLE':need(ref.feasibility==result,'strict')
                retry=int(e['attempts']>1)
                rows.append(dict(**entry,result=result,words=words,credits=price,attempts=e['attempts'],visits=1,
                     opens=0,table_bytes=0,wide=e['units']['wide'],first=box[1],last=box[1],proof=digest(line),
                     feasible=r['feasible'],nearest=r['nearest'],retry=retry,nonnearest=r['nonnearest'],
                     zero_sign=r['zero_sign'],route=e['reason'],shelf_credits=r['credits']))
                events.write(line)
                c.update(calls=1,credits=price,visits=1,retry=retry,nonnearest=int(r['nonnearest']),
                     zero_sign=int(r['zero_sign']),marked=int(box[1]==330),denial_checks=2,
                     cost_up=int(price>int(r['credits'])),shelf_credits=int(r['credits']))
                c[result]+=1;c['peak']=max(c['peak'],price)
        need(next(old,None)is None,'end')
    put(dst/'ledger.csv',rows)
    note=dict(verified=True,events=len(rows),inputs=packhashes(src),files=packhashes(dst),
        methods=dict(Factor330=c),prior=digest((prior/'ledger.csv').read_bytes()))
    (dst/'receipt.json').write_bytes(dump(note))
    print(json.dumps(dict(events=len(rows),methods=note['methods']),sort_keys=True),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    run(*map(Path,sys.argv[1:]))
