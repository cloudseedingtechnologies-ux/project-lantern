"""Two invalid search normalizations determined entirely by exact arithmetic."""
from pathlib import Path
import sys,math,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import A,a,ROOT,need
def examples():
    first=[((x,0,0),(0,)*61,(v,)+(0,)*63,m) for x,v,m in
        ((0,-16,1),(0,16,1),(1,-16,2),(1,16,1),(1,16,1))]
    yield 'zero vector',first,(1,0,0),(0,)*61,0
    second=[]
    for j in range(9):
        for v in ((5,5,5) if j%2==0 else (5,-8,-12)):
            second.append(((0,0,0),(j-4,)+(0,)*60,(v,)+(0,)*63,math.comb(8,j)))
    yield 'zero covariance',second,(0,0,0),(1,)+(0,)*60,1
def test():
    poly={(r['radius'],r['degree']):r['coefficients_Q32'] for r in json.loads(
        a.pin(ROOT/'sources/v22/poly.json','poly.json'))['polynomials']}
    data={}
    for label,rs,u,d,gain in examples():
        key=('test',0,len(rs),0,1,gain)
        s=a.Stream(key[:3],rs,poly)
        g=A.geometry(s)
        need(not g.pairs,'odd cardinality')
        x=s.query(key,u,d)
        first=A.guard(x,g,A.base(x,g),x.Z,10,False)[0]
        f=A.fit(x,g,[],[])
        second=A.guard(x,g,f,x.Z,10)[0]
        B,ss,lo,hi,k=A.parameters(x,f,x.Z,10)
        value=a.dot(B,a.mv(g.G[0],B))
        trial=[A.guard(x,g,f,tuple(a.rn((40000-i)*z,32*40000*x.D*s.n) for z in f.hat),200)[0] for i in (0,1)]
        need(first=='HOLD' and trial==['HOLD','HOLD'] and value==0,'unsafe normalization')
        if label=='zero vector':
            need(ss==0 and second=='HOLD' and g.caps==[324] and x.old=='0000'*64,'zero vector')
            need(all(sum(m*v[0] for av,b,v,m in rs if av[0]==j)==0 for j in (0,1)),'known cancellation')
            truth='PASS'
        else:
            need(ss>0 and second=='MISS' and g.caps==[0] and x.old=='b51f'+'0000'*63,'zero variance')
            need(all(sum(m*v[0] for av,b,v,m in rs if b[0]==j-4)==
                     15*(-1)**j*math.comb(8,j) for j in range(9)),'binomial coefficients')
            box=a.DenseBox(x)
            truth='MISS' if box.N[0]>box.errN[0] and x.Z[0]<0 and not any(x.Z[1:]) else 'HOLD'
            need(truth=='MISS','direct check')
        data[label]=dict(truth=truth,count=len(rs),mass=s.n,old=x.old[:4],norm2=ss,variance=value,caps=g.caps,first=first,second=second,quality=trial)
    return data
if __name__=='__main__':print(json.dumps(test(),sort_keys=True,indent=2))
