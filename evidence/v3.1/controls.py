"""Receiver and numerical controls, including strict conformance against expected results."""
from pathlib import Path
import sys,runpy,struct,json,hashlib,zipfile
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import engine as E,cache31 as C
from engine import need,Q
def check(file=None):
    votes=E.truth()
    data=(R/'archive.bin').read_bytes()
    need(E.h(data)==json.loads((R/'binding.json').read_bytes())['archive'],'unexpected archive')
    if file is not None:
        with open(file,'rb')as f:need(hashlib.file_digest(f,'sha256').hexdigest()=='acb85f65af9cfdd947dfd82821833620b40f5219b6ba1809b16b17a1e2d3afc8','desktop')
        with zipfile.ZipFile(file)as z:
            for f in (R/'desktop').iterdir():
                folder=('records/scoreB' if f.suffix=='.csv'else 'demand6'if f.stem in ('branch','charge_gate','bill','eager_bill')else 'eager6'if f.stem in ('eager','eager_meter')else 'demand6/kit')
                need(f.read_bytes()==z.read('Lantern-Desktop-Demand-v1.0.0/'+folder+'/'+f.name),'parent '+f.name)
    k=reads=0
    trials={}
    def reject(name,fn):
        try:fn()
        except ValueError:trials[name]=trials.get(name,0)+1;return
        raise ValueError('unexpected admission '+name)
    def admit(c,truth):
        need(c.all()==truth,'expectation')
    def ingest(c,b):
        c.image=b
        c.all()
    for panel,name,u,raw,perm in E.inputs():
        refs=votes[u]
        for m in E.methods:
            pk=E.pack(raw,m)
            for b in C.SIZES:
                if m==E.methods[0]:
                    size=int.from_bytes(data[k:k+2],'little');k+=2
                    view=data[k:k+size];k+=size
                    root=data[k:k+32];k+=32
                c=C.Cache(bytes.fromhex(u),b,'lazy',m)
                if m==E.methods[0]:
                    c.image,c.root=view,root
                    admit(c,refs)
                else:
                    for q in perm:c.step(q,refs.__getitem__)
                # A capacity and noninterference test on a new RAM image. The
                # expected digest remains separate from the packet it authenticates.
                need(not any(pk[12288:12800]),'padding')
                data2=pk[:12288]+c.image+pk[12288+len(c.image):]
                need(len(data2)==15872 and c.image==data2[12288:12288+len(c.image)],'layout')
                for q in (perm[0],perm[-1]):
                    need(E.run(data2,m,q)==refs[q],'interference');reads+=1
                if m==E.methods[0] and name=='demand00':
                    reject('zero_query',lambda:c.step(0,None))
                    reject('wrong_digest',lambda:ingest(c,view[:-1]+bytes([view[-1]^1])))
                    reject('short',lambda:ingest(c,view[:-1]))
                    reject('extra',lambda:ingest(c,view+b'\0'))
                    c.image=view
                    original=c.tag
                    c.tag=original[:-1]+bytes([original[-1]^1])
                    reject('swapped_source',c.all)
                    c.tag=original
                    d=C.Cache(bytes.fromhex(u),b,'lazy',m)
                    need(d.all()=={},'absent')
                    def fail(q):return 'HOLD',None
                    need(d.step(1,fail)[0]==('HOLD',None)and d.all()=={1:('HOLD',None)},'hold')
                    for q in perm:
                        if q!=1:d.step(q,refs.__getitem__)
                    reject('lost_answer_with_consistent_hash',lambda:admit(d,refs))
                    d=C.Cache(bytes.fromhex(u),b,'lazy',m)
                    bad=dict(refs)
                    v,a=bad[1]
                    need(v=='YES' and a[0]==0,'control')
                    bad[1]=(v,(32768,*a[1:]))
                    for q in perm:d.step(q,bad.__getitem__)
                    need(d.all()==bad,'valid layout')
                    reject('altered_sign_with_consistent_hash',lambda:admit(d,refs))
                    wrong=bytearray(view);wrong[44:46]=b'\0\0'
                    c.root=C.H(wrong)
                    reject('directory_with_new_digest',lambda:ingest(c,bytes(wrong)))
        if name=='demand34':
            b=E.pack(raw,'Branch102');x,f,mask=E.box(b,'Branch102',-1)
            old=E.proposal(x,f)
            fixed=E.run(b,'Branch102',-1)
            need(fixed==('IMPOSSIBLE',(32768,0,0,0))and old==(0,32768,32768,0),'historical failure')
            reg=dict(name=name,q=-1,raw=u,box=x,frac=f,first=old,corrected=fixed)
    need(k==len(data),'extra packet')
    oracle=runpy.run_path(str(R/'ref/oracle.py'))['decide']
    base=struct.pack('<5h',0,80,0,0,0)*2048
    for w,expect in [([0x3f30,0,0,0],'YES'),([0x3f31,0,0,0],'FAIL'),([0x3f30,1,0,0],'FAIL')]:
        need(oracle(base,1,w)['verdict']==expect,'exact 1/10')
    return dict(negative=trials,legacy_regression=reg,interface_equality_controls=3,padding_calls=reads,decoded_frames=576,exact_cold=96*2,short_and_zero_cap_controls=96*2*2)
if __name__=='__main__':print(json.dumps(check(*sys.argv[1:]),indent=2,sort_keys=True))
