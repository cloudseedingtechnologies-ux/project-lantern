"""Reconstruct the opposite-feasibility example and compare actual archived bytes."""
from pathlib import Path
import runpy,hashlib,sys,lzma,json,csv
def need(x,s):
    if not x:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def main(path):
    root=Path(__file__).resolve().parents[1]
    a=runpy.run_path(str(root/'alias_review/verify.py'))
    z=a['root']();weights=a['weights'](z)
    packets=[];alternate=[];seen=[]
    print('q=(1,0)  exact tolerance 1/10')
    for k in ('lower','upper'):
        meta,wire,packet,_,_,_=a['analyze'](k,weights,z)
        name=k+'1'
        alt=(path/(name+'.ridge')).read_bytes()
        packets.append(packet);alternate.append(alt)
        need(packet==(path/(name+'.band')).read_bytes()and wire==(path/(name+'.raw')).read_bytes(),'wire or packet')
        truth=meta['truth']
        ok=truth['optimal_feasibility']=='POSSIBLE'
        need(ok==(k=='lower')and (truth['eta_minus_tenth_ceil']<0 if ok else truth['eta_minus_tenth_floor']>0),'sign')
        print(k,'optimal error minus 0.1',format(truth['eta_minus_tenth_approx'],'.15e'),truth['optimal_feasibility'])
        seen.append((name,sha(wire),sha(alt),'YES' if ok else'IMPOSSIBLE'))
    need(packets[0]==packets[1] and alternate[0]!=alternate[1],'alias or repair')
    print('Band',len(packets[0]),'equal bytes, SHA-256',sha(packets[0]))
    print('Ridge differing bytes',a['differing'](*alternate))
    ledger=path/'ledger.csv.xz'
    with (lzma.open(ledger,'rt')if ledger.is_file()else (path/'ledger.csv').open())as f,lzma.open(path/'events.jsonl.xz','rb')as g:
        matched=[];same=[];fifth=[]
        for row,line in zip(csv.DictReader(f),g,strict=True):
            if (row['a'],row['b'])!=('1','0')or row['panel']!='pair':continue
            need(sha(line[:-1])==row['proof'],'identity')
            data=json.loads(line)
            before=data['original'];after=data['event']
            need(row['name']==data['name']and before['outcome']=='HOLD'and after['outcome']==row['verdict'],'votes')
            if row['name'].endswith('1'):
                same.append(before)
                matched.append((data['name'],data['raw'],data['tree'],after['outcome']))
                need(after['words']==([1]*4 if data['name']=='lower1'else []),'words')
            if row['name'].endswith('5'):
                fifth.append(data['tree'])
                need(row['verdict']=='HOLD','uncertainty')
    need(sorted(matched)==sorted(seen)and same[0]==same[1],'proof comparison')
    need(len(fifth)==2 and len(set(fifth))==1,'fifth row control')
    print('PASS. Opposite signs. Identical original traces. Archived repair splits the first pair and holds the fifth.')
    print('Run the ridge job to regenerate the reader itself.')
if __name__=='__main__':
    need(sys.flags.isolated and __debug__,'use python3 -IBS')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'records/ridge')
