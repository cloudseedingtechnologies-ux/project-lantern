"""Post-selection full-reader control for one additional degree on six bit lengths.
Python standard library. Use as python3 -IBS step.py BASE. Results are retrospective.
"""
import json,sys,csv,lzma,hashlib
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check import BASE,need,trial,expanded,moment_orders,rows
import one_more
orig=(BASE/'post/expanded.py').read_text().split('from series import',1)[1]
modified=(HERE/'one_more.py').read_text().split('from series import',1)[1]
need(modified==orig.replace('48 if ell<=34 else 40','48 if ell<=34 else 41 if ell<=40 else 40'),'single change')
rom=(BASE/'scripts/series.bin').read_bytes()
need(one_more.provision()==rom,'image')

def inspect(tag,key,t,physical,old,answer,status):
    need(trial.key(t,physical)==key,'identity')
    bank=trial.stream.build(physical)
    current=one_more.decide(bank,t,rom)
    need(trial.words(current[0])==answer and current[1] in ('HOLD',status),'truth')
    need(old['expanded']=='HOLD' or current[1]==old['expanded'],'lost decision')
    signal='unaffected'
    selected=one_more.route(t)
    if selected:
        a,k=selected
        e=(12*a).bit_length()
        if 35<=e<=40 and not any(current[6]):
            need(int(old['expanded_vote'])==0 and current[-1]==(a,k,0,0,0)
                 and current[1]==status=='YES','zero polynomial')
            signal='identity'
        elif 35<=e<=40:
            p=moment_orders(current[6],a,k,0,[40,41])
            need(p[40]['vote']==int(old['expanded_vote']) and p[41]['vote']==current[-1][-1]
                 and p[41]['schedule_ok'],'unbounded direct sum')
            need(p[40]['vote'] in (0,p[41]['vote']),'lost strict vote')
            signal=str(p[40]['vote'])+' to '+str(p[41]['vote'])
    if signal=='unaffected':
        need(old['expanded']==current[1] and old['expanded_rule']==current[8],'unchanged rule')
    return dict(group=tag,key=key,prior=old['expanded'],result=current[1],
        rule=current[8],transition=signal,hash=hashlib.sha256(trial.js(current)).hexdigest())

def main():
    tested=[]
    with (HERE/'records/E.csv').open() as archive:
        for x,y,z in zip(rows('inputs'),rows('truth'),csv.DictReader(archive),strict=True):
            key,_,_,t,physical,_=x
            need(key==y[0]==z['key'],'pairing')
            tested.append(inspect('E',key,t,physical,z,trial.words(y[2]['words']),'YES' if y[2]['feasible'] else 'NO'))
    with (HERE/'records/edges.csv').open() as archive,lzma.open(HERE/'records/physical.jsonl.xz') as f:
        for raw,z in zip(map(json.loads,f),csv.DictReader(archive),strict=True):
            _,_,_,t,physical,_,rs=raw
            need(rs[0][0]==z['key'] and rs[1][0]==z['reflected_key'],'edge pairing')
            tested.append(inspect('edges',rs[0][0],t,physical,z,rs[0][2],'YES'))
            tested.append(inspect('mirror',rs[1][0],-t,[[x,6-j,w,c] for x,j,w,c in physical],z,rs[1][2],'YES'))
    counts={}
    for tag in ('E','edges','mirror'):
        data=[r for r in tested if r['group']==tag]
        counts[tag]=dict(n=len(data),old_new=Counter(r['prior']+'_'+r['result'] for r in data),
             votes=Counter(r['transition'] for r in data),rules=Counter(r['rule'] for r in data))
    need(len(tested)==1104 and counts['edges']==counts['mirror'],'size')
    # The largest relative change in consecutive Taylor sums at order 40,
    # plus the next sufficient radius, stays strictly within the previous radius.
    need((32<<60)+1 < 41<<60 and 41*40<=1640,'strict comparison')
    print(json.dumps(dict(totals=counts,records=tested,scope='Additional retrospective control, chosen after inspecting probes.'),
                     sort_keys=True,indent=2))
if __name__=='__main__':main()
