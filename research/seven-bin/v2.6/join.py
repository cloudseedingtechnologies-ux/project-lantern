"""Recompute paired wins, abstentions and losses. Refuse any altered input join."""
import csv,sys,json,lzma,hashlib,io
from pathlib import Path
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anchors import need
def generate(folder):
    inventory=json.loads((folder/'ledgers.json').read_bytes())
    truth={};votes={};res=[];radix={};totals=0
    for name,data in inventory.items():
        raw=lzma.decompress((folder/'ledger'/(name+'.xz')).read_bytes())
        need(hashlib.sha256(raw).hexdigest()==data['sha256'] and raw.count(b'\n')==1+data['entries'] and len(raw)==data['bytes'],'ledger seal')
        seen=set()
        armset=['plain','single','direct','indexed'] if name.startswith('b') else ['radix'] if name=='tight.csv' else ['single','radix']
        B=10 if name=='tight.csv' else int(name[1:-4])
        counts=defaultdict(Counter)
        for i,r in enumerate(csv.DictReader(io.StringIO(raw.decode('ascii')))):
            fam,key=r['family'],r['key']
            need(int(r['i'])==i and key not in seen and len(key)==64,'identity')
            seen.add(key)
            ref=(r['feasible'],r['nearest'],fam,r['case'])
            need(ref==truth.setdefault(key,ref),'reference disagreement')
            pop='legacy' if fam=='legacy' else 'transfer' if fam.startswith('transfer_') else 'development'
            for n in armset:
                totals+=1
                def f(k):return r[n+'_'+k]
                ok=int(f('pass'))
                need(0<=int(f('slots'))<=B and len(f('words'))==256 and len(f('margins_sha'))==64,'shape')
                need(f('exact') in ('good','bad') and ((f('exact')=='good' and 0<=int(f('ppq'))<=10**14) or (f('exact')=='bad' and not f('ppq'))),'reference check')
                need(not ok or (r['feasible']=='1' and f('exact')=='good'),'false pass')
                if n=='single':
                    item=tuple(f(h) for h in 'route slots lo mid hi words margins_sha pass exact ppq'.split())
                    need(item==votes.setdefault((key,B),item),'single mismatch')
                if n=='radix' and B>=10:
                    item=(f('mid'),f('words'),f('pass'),f('exact'),f('ppq'))
                    need(item==radix.setdefault(key,item),'tight comparison')
                if n=='single' and 'plain' not in armset:continue
                other=int(r.get('single_pass',ok))
                for group in ('all',fam):
                    v=counts[(pop,group,n)]
                    v['cases']+=1;v['feasible']+=int(r['feasible']);v['single']+=other
                    v['accepted']+=ok;v['wins']+=ok*(1-other);v['losses']+=other*(1-ok)
                    v['both']+=ok*other;v['neither']+=(1-ok)*(1-other)
                    v['refused_but_accurate']+=(1-ok)*(f('exact')=='good')
                    v['max_slots']=max(v['max_slots'],int(f('slots')))
                    v['worst_ppq']=max(v['worst_ppq'],int(f('ppq') or 0)*ok)
        for (pop,fam,n),v in sorted(counts.items()):
            if name=='tight.csv':
                v['single']=v['wins']=v['losses']=v['both']=v['neither']=''
                n='tight'
            res.append(dict(source=name,budget=B,population=pop,family=fam,arm=n,**v))
    need(len(truth)==6479 and len(radix)==6479 and len(votes)==6479*6 and totals==168691,'counts')
    return res
if __name__=='__main__':
    rr=generate(Path(__file__).resolve().parent/'evidence')
    w=csv.DictWriter(sys.stdout,list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
