"""Exact physical comparison and strict budget controls, no private challenge."""
from pathlib import Path
import sys,json,hashlib
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'finite_audit')]
import verify,adaptive,test_verify as test
import finite,fold
from sources import truth,need
LABELS=('Root32','Deep32','Fold32')
def build(raw,rom,label):
    return fold.build(raw,rom)if label=='Fold32'else finite.build(raw,rom,label)
def load(raw,tree,rom,label):
    return adaptive.layout(raw,tree,rom)if label=='Fold32'else verify.layout(raw,tree,rom,finite.BYTE[label])
def account(raw,tree,label):
    return fold.setup(finite.account(raw,'Root32'),tree)if label=='Fold32'else finite.account(raw,label)
def vote(tree,rom,q,label,limit=24576):
    return fold.read(tree,rom,q,limit)if label=='Fold32'else finite.read(tree,rom,q,label,limit)
def check(z,ref,box):
    centers,f,r,mask=box
    need(z['attempts']==1 and len(z['trace'])==1 and (len(z['visits'])==1 or z['trace'][0]['action']=='swift' and 1<=len(z['visits'])<=8) and not z['opens'],'actions')
    tr=z['trace'][0]
    need((tuple(tr['centers']),tr['fraction'],tr['radius'],tr['mask'])==(tuple(centers),f,r,mask),'identity')
    proposal,result=verify.vote(*box)
    need(z['outcome']==result and tuple(proposal)==tuple(tr['words']),'vote')
    need(tuple(z['words'])==(tuple(proposal)if result=='YES'else ()),'delivery')
    rad=tuple(0 if mask>>i&1 else r for i in range(4))
    need(ref.contains_y(tuple(x-d for x,d in zip(centers,rad)),tuple(x+d for x,d in zip(centers,rad)),1<<(f+133)),'containment')
    if result=='YES':need(ref.check(proposal)[0]=='PASS' and ref.feasibility=='POSSIBLE','actual')
    if result=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','infeasible')
def controls():
    rom=finite.make()
    verify.verify_rom(rom)
    need(rom==test.ROM,'table')
    zero=[(0,0,0,0,0)]*2048
    maxs=[(-128,128,128,-128,-128)]*2048
    corpus=[zero,maxs,test.random_rows(),test.difference(15),test.difference(13,4,252),test.difference(13,4,253)]
    result={};total=Counter()
    for i,rows in enumerate(corpus):
        raw=test.raw(rows)
        for label in LABELS:
            tree=build(raw,rom,label)
            boxes=load(raw,tree,rom,label)
            meta=account(raw,tree,label)
            votes=Counter()
            for q in finite.TICKS:
                z=vote(tree,rom,q,label)
                check(z,truth.reference(raw,q),boxes[q])
                outcome=z['outcome']
                votes[outcome]+=1
                if q==1:
                    focus=outcome
                    if i>=4:need(focus==('HOLD'if label=='Root32'else 'YES'if i==4 else 'IMPOSSIBLE'),'control')
                cost=z['credits']
                need(vote(tree,rom,q,label,cost)==z,'inclusive')
                x=vote(tree,rom,q,label,cost-1)
                need(x['denied']and not x['words']and x['outcome']=='HOLD','under')
                total['billing']+=2
                total['checked']+=1
            for pos in (0,3,21,499,15871):
                try:load(raw,bytes(test.mutate(tree,pos)),rom,label)
                except (ValueError,ArithmeticError):total['rejections']+=1
                else:raise ValueError('mutation')
            result[str(i)+'/'+label]=dict(at_one=focus,outcomes=votes,setup=meta,packet=hashlib.sha256(tree).hexdigest())
    return dict(total=total,details=result,rom=hashlib.sha256(rom).hexdigest())
if __name__=='__main__':print(json.dumps(controls(),sort_keys=True,indent=2))
