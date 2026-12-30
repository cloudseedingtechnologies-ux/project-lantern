"""Guarded fresh applications. Covers two zero denominators and two hard misses."""
from pathlib import Path
import sys,os,math,copy
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'cap')]
from batch import series
from compact128 import live,make,L,need
def examples():
    first=[((x,0,0),(0,)*61,(v,)+(0,)*63,m) for x,v,m in
        ((0,-16,1),(0,16,1),(1,-16,2),(1,16,1),(1,16,1))]
    yield 'zero-vector',first,(1,0,0),(0,)*61,0
    second=[]
    for j in range(9):
        for v in ((5,5,5) if j%2==0 else (5,-8,-12)):
            second.append(((0,0,0),(j-4,)+(0,)*60,(v,)+(0,)*63,math.comb(8,j)))
    yield 'zero-covariance',second,(0,0,0),(1,)+(0,)*60,1
def doc(rs,u,d,T,g):
    return L.json.loads(L.canonical(dict(rows=[dict(a=a,b=b,v=v,mass=m) for a,b,v,m in rs],
          queries=[dict(u=u,d=d,gain=g,T=T)])))
def test(proposing):
    cases=[];ledger=[]
    for tag,rs,u,d,g in examples():
        cases.append((tag,doc(rs,u,d,1,g)))
    for label,head,rs,qs in series('further'):
        if head[0]!='original' or head[1] not in (1988211,1988223):continue
        pos=0 if head[1]==1988211 else 5
        T=2 if pos==0 else 1
        (key,u,d),=[row for row in qs if row[0][3:]==(pos,T,16)]
        cases.append(('first' if pos==0 else 'second',doc(rs,u,d,T,16)))
    for tag,document in cases:
        path=ROOT/'live'/('proof.json' if tag=='second' else tag+'.json')
        if proposing:
            t=make(document)
            if tag=='second':L.dump(ROOT/'live/input.json',document)
            L.dump(path,t)
        t=make(document,L.parse(path))
        r=t['answers'][0];cost=t['costs'][0];attempted=cost['attempted']
        if tag.startswith('zero'):
            need(r['method']=='HOLD','zero denominator control')
            rs,qs=L.inputs(document)
            st,meta=L.seal(rs,L.coeffs(ROOT/'sources'));x=next(st.queries(qs))
            outcome=live.eligibility(st,x)
            need(outcome in ('zero orientation','zero variance'),'unexpected guard')
        else:
            outcome='post hoc'
            need(r['method']=='mean' and r['original']=='MISS' and r['terms']==128,'bounded correction')
        reject=[]
        for field in ('result','attempts','input','extra','missing'):
            bad=copy.deepcopy(t)
            if field=='result':bad['answers'][0]['hex']='00'*128
            if field=='attempts':bad['costs'][0]['attempted']+=1
            if field=='input':bad['input_sha256']='0'*64
            if field=='extra':bad['claims']='verified'
            if field=='missing':bad['proofs'][0]=[]
            try:make(document,bad)
            except (ValueError,StopIteration,IndexError):reject.append(field)
            else:raise ValueError('changed proof accepted')
        ledger.append(dict(tag=tag,decision=r['method'],old=r['original'],words=r['hex'],outcome=outcome,
                           fits=cost['proof_count'],attempted=attempted,support=r['terms'],rejected=reject))
    need(len(ledger)==4,'fixture count')
    print(L.json.dumps(ledger,sort_keys=True,indent=2))
if __name__=='__main__':
    os.umask(0o077);test(sys.argv[1:]==['--propose'])
