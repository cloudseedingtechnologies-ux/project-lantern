"""Gauge and low-rank controls. No modifications to the sealed policies."""
from fractions import Fraction as F
from pathlib import Path
import runpy,json,csv,io
A=runpy.run_path('bands.py');G=A['G'];dot=G['dot'];S=A['S']
def transforms(p):
    v=p['v'];U=p['U'];c=p['c'];n=len(c);raw=G['data'](p)
    k=dot(c,c) or 1
    exact,scale=A['gauge'](raw,p)
    b=[dot(col,c) for col in zip(*U)]
    ratios=[]
    for col in zip(*U):
        a=sorted((F(x,y),abs(y)) for x,y in zip(col,c) if y)
        if not a:ratios.append(F(0));continue
        score=-sum(w for t,w in a)
        for t,w in a:
            score+=2*w
            if score>=0:break
        ratios.append(t)
    M=S['lcm'](*(x.denominator for x in ratios))
    candidates=[('zero',[0]*len(v),1),('ls',b,k),('median',[int(x*M) for x in ratios],M)]
    # Compare only finite candidates with exact rational arithmetic.
    results=[]
    for method,h,d in candidates:
        U2=[[d*a-x*y for a,y in zip(row,h)] for row,x in zip(U,c)]
        j=0
        for q in [-sum(map(abs,c)),sum(c),sum(map(abs,c))]:
            Y=[d*a+q*y for a,y in zip(v,h)]
            data=G['data'](dict(v=Y,U=U2,c=c));m=data[2]
            if method=='ls' and data!=exact(q):raise AssertionError((method,q))
            if method=='ls':j+=1
        degree=sum(bool(x) for x in m)
        off=F(2*sum(map(abs,m)),d*d)
        radius=F(sum(dot(z,z) for z in U2),d*d)
        # Total weighted gap between a prefix/suffix pair. Larger spans
        # expose the interaction at more cuts under the natural order.
        length=F(sum(abs(m[G['edge'](i,j)])*(i-j) for i in range(n) for j in range(i)),d*d)
        results.append([method,degree,off,radius,length])
    if results[1][3]!=min(r[3] for r in results):raise ValueError('least squares')
    return results
def controls():
    # Exact hub with private coordinates, 8 pages. True sign weights include negatives.
    c=[1,-1,2,-2]*2
    U=[[3*z]+[int(i==j) for j in range(8)] for i,z in enumerate(c)]
    examples={'matched_hub':dict(U=U,c=c,v=[0]*9),
       'orthogonal':dict(U=[[1,0],[0,1]],c=[1,1],v=[0,0]),
       'zero_credit':dict(U=[[1,0],[1,0]],c=[0,0],v=[0,0])}
    out=io.StringIO();w=csv.writer(out,lineterminator='\n')
    w.writerow(['id','method','edges','off_diagonal_L1','frobenius_sq','weighted_length'])
    for p in map(json.loads,open('original.jsonl')):
        for r in transforms(p):w.writerow([p['id'],*r])
    for key,p in examples.items():
        for r in transforms(p):w.writerow([key,*r])
    # Shift invariance with a common translation coefficient and exact class.
    records=0
    for c in [(0,1,2),(-2,1,1),(1,0,-1)]:
        for d in [(3,-1,2),(2,5,1)]:
            for a in (-2,0,1,3):
                for r in S['reachable'](*S['spectrum'](c)):
                    L=S['scale'](c)
                    h=S['support'](d,c,r,r,L)
                    shifted=S['support']([x-a*y for x,y in zip(d,c)],c,r,r,L)
                    if shifted!=h-L*a*r:raise AssertionError((c,d,a,r))
                    records+=1
    # Contribution q^2 ||a||^2, cross term, discarded residuals and scale controls.
    assert 4>F(3,2)**2>=2
    assert 4+4<9<16 and 12<16
    assert 10002<F(20003,200)**2<10004
    return {'gauges.csv':out.getvalue(),'negative.json':json.dumps(dict(
        invariant_checks=records,missing_cross=dict(u=2,c=1,a=1,D='5/2',q=-1,wrong=2,true=4,limit='9/4'),
        tiny_edge=dict(U=[[100,1],[0,1]],D='20003/200',wrong=10002,true=10004),
        frobenius=dict(n=4,diagonal=4,residual_norm2=12,wrong_upper=8,exact=16,D=3),
        residual_credit=dict(c=[1,2],reachable=[-3,-1,1,3],empty=0),
        factor=dict(d=[1],c=[0],constant=-1,wrong=0,correct=1)),sort_keys=True,indent=2)+'\n'}
if __name__=='__main__':
    for name,s in controls().items():
        with open(name,'x') as f:f.write(s)

