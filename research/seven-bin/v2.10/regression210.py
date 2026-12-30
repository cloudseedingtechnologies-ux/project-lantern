"""Historical controls never included in fresh results."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture210 import *
from confirm import cases
from post import separator
def past():
    prev=root/'v29'
    with lzma.open(prev/'frozen/evidence/prefix.csv.xz','rt')as file:
        for (s,f,lab,t,rows),m in zip(cases(),csv.DictReader(file),strict=True):
            yield 'prior10034',m['key'],t,rows,m['words_hash'],int(m['truth'])
    with lzma.open(prev/'evidence/inputs.jsonl.xz','rt')as file,(prev/'Lantern_v2_9_Decisions.csv').open()as dec:
        for line,m in zip(file,csv.DictReader(dec),strict=True):
            key,_,_,t,r,_,_=json.loads(line)
            require(m['key']==key,'prior key')
            yield 'prior2400',key,t,r,sha(bytes.fromhex(m['nearest'])),int(m['feasible'])
    for m in json.loads((prev/'evidence/midpoint.json').read_text()):
        y=m['feasible'];r=old.rows(m['z'],y)
        w=([0,0,0,0,9,3,3]+[0]*57 if y else [0]*64)
        yield 'midpoint10',m['input'],1,r,sha(bytes.fromhex(pack(w))),int(y)
    for m in json.loads((prev/'evidence/separator.json').read_text()):
        t,r,_=separator.create(m['k'],m['s'])
        yield 'separator18',m['key'],t,r,sha(bytes.fromhex(pack([1]+[0]*63))),int(m['feasible'])
def regress(path):
    checkfreeze();images=roms()
    with path.open('x') as dst:
        w=csv.writer(dst,lineterminator='\n')
        w.writerow('set id tick feasible reader accurate_gate nearest_proved strict same_reference_words main_div extra_div'.split())
        for index,(study,key,t,rows,truth,y) in enumerate(past()):
            require(key==sha(canonical(t,rows)),'row binding')
            bank,_,_=data(rows,t)
            for name in (arms if index>=12434 else ('wide',)):
                z,v,n,s,lo,hi,u,b=measure(name,bank,t,images[name])
                same=sha(bytes.fromhex(z))==truth
                require((not n or same)and(v!='NO' or not y)and(v!='YES' or y and same),'prior')
                w.writerow([study,key,t,y,name,v,n,s,int(same),u[0],b[0]])
    print('historical',index+1,flush=True)
if __name__=='__main__':regress(Path(sys.argv[1]))
