"""Optional all-history check. Supply base and the base full replay's completed directory.
python3 -IBS contact/history_lanes.py ../Lantern-Desktop-Seven-Bins-v1.0.0 ../base-full
Every input is hashed. Complete baseline records and predicted words are checked.
"""
from pathlib import Path
import hashlib,json,sys
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
REPLAY=Path(sys.argv[2]).resolve()
sys.path[:0]=[str(HERE),str(BASE/'post'),str(BASE/'scripts'),str(BASE/'engineering')]
import audit,cancellation,single,fast_center,trial,final_trial,check_center
from audit import digest,need,js
def allrows():
    s=REPLAY/'v29'
    for line in (s/'SHA256SUMS').read_text().splitlines():
        code,file=line.split('  ',1)
        need(digest((s/file).read_bytes())==code,'source '+file)
    for panel,k,t,rows,_,yes,words in check_center.sources(s,REPLAY,REPLAY/'legacy'):
        yield panel,k,t,rows,'YES' if yes else 'NO',words
    for k,_,t,rows,code,truth in audit.paired(BASE,'fifth'):
        yield 'E',k,t,rows,truth,digest(bytes.fromhex(code))

def main():
    rr=json.loads((REPLAY/'RECEIPT.json').read_bytes())
    need(rr['mode']=='full' and rr['status']=='PASS','base replay')
    need(digest((REPLAY/'v29/SHA256SUMS').read_bytes())=='6b7b0439f59b60110b1f5bf337571d688aed27c0d91f092c70eafd456838a53f','v2.9')
    prior=json.loads((BASE/'evidence/fast.json').read_bytes())
    src=(BASE/'scripts/series.bin').read_bytes()
    need(src==single.provision(),'common image')
    tables=audit.tables()
    baseline=hashlib.sha256();overall=hashlib.sha256()
    panels=Counter();cases=defaultdict(Counter);trans=Counter();tests=Counter();witnesses=[]
    discrep=[];hot=[];count=0
    for panel,k,t,rows,truth,words in allrows():
        bank=fast_center.build(rows)
        need(trial.key(t,rows)==k,'physical key')
        z=fast_center.decide(bank,t,src)
        need(digest(bytes.fromhex(trial.words(z[0])))==words and z[1]==truth,'known grade')
        baseline.update(js([k,final_trial.report(z[:10]),z[10]])+b'\n')
        panels[panel]+=1
        if z[10] is None or z[8] in ('margin','nearest','tiny','distance'):
            # Identical branches, use the same record. Changed logic comes after these tests.
            new=z[:10]+(None,)
            tests['bypass']+=1
        else:
            new=single.decide(bank,t,src,tables)
            need(new[0]==z[0] and new[2:8]==z[2:8] and new[9]==z[9],'same arithmetic')
            need(new[10] is not None,'covered')
            h,status,bits,values,vote=new[10]
            tests[str(h)+'_'+status]+=1
            count+=1
        answer,proof=cancellation.complete(new,t,bank)
        if proof:
            d,n,words_decoded=audit.unpack(t,rows,trial.words(new[0]))
            need(audit.margin(d,n,words_decoded)==list(new[6]),'physical margin')
            nz=audit.certify(n[proof[0]],abs(t))
            need(nz[0] in (1,-1),'first square is nonzero')
            witnesses.append([k,proof,nz])
        need(new[1] in ('HOLD',truth) and answer in ('HOLD',truth),'contradiction')
        tran=z[1]+'_'+new[1]+'_'+answer
        trans[tran]+=1
        cases[panel][tran]+=1
        entry=[panel,k,tran,z[8],new[8],digest(js(new)),digest(js(proof))]
        overall.update(js(entry)+b'\n')
        if new[10] is not None:hot.append(entry)
        if z[1]!=answer:discrep.append(entry)
    need(panels==prior['confirmed'] and baseline.hexdigest()==prior['all_records'],'matched record stream')
    print(json.dumps(dict(count=sum(panels.values()),recomputed_changed_branch=count,
            unchanged_branches_reused=tests['bypass'],checked_words=64*sum(panels.values()),
            populations=panels,by_panel=cases,transitions=trans,stages=tests,remaining=discrep,
            base_stream=baseline.hexdigest(),paired_stream=overall.hexdigest(),witnesses=witnesses,changed_branch_rows=hot),
            sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
