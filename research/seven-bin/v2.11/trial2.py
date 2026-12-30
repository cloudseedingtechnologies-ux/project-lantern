"""Separate confirmation. A complete capture must match its commitment before grading."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from oracle211 import *
import probe
from collections import Counter
def collect(out):
    import confirm
    check('PRESEED','DRAW','POLICY2','READY2','DRAW2')
    seed=bytes.fromhex((base/'SEED2').read_text().strip());rom=roms()['wide']
    h=oldids();banks=set()
    for i,k,b,*_ in past():h.add(k);banks.add(b)
    with lzma.open(base/'evidence/input.jsonl.xz','rt')as f:
        for line in f:
            k,b,*_=json.loads(line);h.add(k);banks.add(b)
    with (out/'second.jsonl').open('xb')as f:
        for fam,serial,t,r in confirm.cases(seed):
            bank,d,n=data(r,t);k=sha(canonical(t,r));b=sha(code([abs(t),d,n]))
            z=zoomcap.zoom(bank,t,rom);v=new(bank,t,rom)
            u=probe.audit(bank,t,rom)
            f.write(code([k,b,fam,serial,t,r,int(k in h),int(b in banks),z,v,u])+b'\n')
    with (out/'CAPTURE2').open('x')as f:print(sha((out/'second.jsonl').read_bytes()),' second.jsonl',file=f)
def grade(line):
    k,b,fam,serial,t,r,o1,o2,z,v,u=json.loads(line)
    d,n=reader._bins(t,r)
    require(k==sha(canonical(t,r))and b==sha(code([abs(t),d,n])),'binding')
    w,y,p1=full.solve(r,t);a=pack(w)
    wr,yr,g,p2,f=reader.check(t,r,w)
    require(w==wr and y==yr and y==g,'independent')
    require(z[0]==v[0] and v[-2][0]==z[-2][0]==u[3]==64 and z[-1][0]==int(0<abs(t)<=1<<60) and v[-1][0]==0,'counters')
    vals=[]
    for word,vote,near in [(z[0],z[1],z[2]),(v[0],v[1][-1],v[2]),(u[2],u[0],u[1])]:
        require((not near or word==a)and (vote=='HOLD' or near and y==(vote=='YES')),'incorrect')
        vals.extend([vote,near,sum(x!=j for x,j in zip(w,unpack(word)))])
    return [k,b,fam,serial,t,o1,o2,int(y),a,*vals,z[-1][0],*u[3:],p1,p2]
def report(out,jobs):
    check('POLICY2','READY2','DRAW2')
    from concurrent.futures import ProcessPoolExecutor
    require((base/'evidence/CAPTURE2').read_bytes()==(out/'CAPTURE2').read_bytes() and (out/'CAPTURE2').read_text().split()[0]==sha((out/'second.jsonl').read_bytes()),'commit')
    with ProcessPoolExecutor(max_workers=jobs)as ex,(out/'Lantern_v2_11_Confirmation.csv').open('x')as f,(out/'second.jsonl').open('rb')as g:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('key bank family label tick prior_input prior_bank feasible nearest_hex Zoom allZ errZ Tangent allT errT Limbs allL errL extraZ divs dividend divisor flips adds products bits direct euler'.split())
        for i,row in enumerate(ex.map(grade,g,chunksize=12),1):
            writer.writerow(row)
            if i%200==0:print(i,flush=True)
    rows=list(csv.DictReader((out/'Lantern_v2_11_Confirmation.csv').open()))
    for k in ['Zoom','Tangent','Limbs','feasible','prior_input','prior_bank','allL']:
        print(k,Counter(x[k]for x in rows))
    print('rows, distinct, bank',len(rows),len({x['key']for x in rows}),len({x['bank']for x in rows}))
if __name__=='__main__':
    where=Path(sys.argv[2]).resolve()
    if sys.argv[1]=='capture':collect(where)
    else:report(where,4)
