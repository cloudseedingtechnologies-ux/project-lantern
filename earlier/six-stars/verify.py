"""Independent stream consumer. No search code imported. Verifies the verdict,
witness, proof semantics and branch accounting for every complete result.
The audit process has separate memory from the search budget."""
import hashlib,json,sys
from itertools import product
from pathlib import Path

def require(ok,msg='bad proof'):
    if not ok: raise ValueError(msg)
def unique(pairs):
    q=dict(pairs)
    require(len(q)==len(pairs),'duplicate key')
    return q
def obj(s):return json.loads(s,object_pairs_hook=unique)

def component_sum(active,field,J):
    # Independently identify a component by graph closure, infer the sign of
    # the common interaction from a triangle product, and check every edge.
    rem=set(active); total=0
    while rem:
        first=min(rem); S={first}
        while True:
            add={j for j in rem if any(i!=j and J[i][j] for i in S)}
            if add<=S:break
            S.update(add)
        rem-=S
        if len(S)==1:
            total+=abs(field[first]); continue
        seq=sorted(S); second=seq[1]; k=abs(J[first][second])
        require(k>0,'missing clique edge')
        if len(seq)>2 and J[first][second]*J[second][seq[2]]*J[seq[2]][first]<0:k=-k
        orientation={i:(1 if i==first or J[first][i]==k else -1) for i in seq}
        for i in S:
            for j in S:
                if i!=j:require(orientation[i]*orientation[j]*J[i][j]==k,'bad switch')
        values=sorted(orientation[i]*field[i] for i in S)
        m=len(values)
        # Count minus signs, choosing the smallest fields. Within each sign
        # class pairs agree, across the partition they disagree.
        total+=max(sum(values[t:])-sum(values[:t])+
                   k*(m*(m-1)//2-2*t*(m-t)) for t in range(m+1))
    return total

def verify(x,r,src):
    require(set(x) in ({'id','a','u','v0','c'},{'id','a','u','v0','c','family'}))
    require(isinstance(x['id'],str) and x['id'].strip() and r['id']==x['id'],'ID')
    if 'family' in x:require(type(x['family']) is str)
    v=x['v0']; u=x['u']; a=x['a']; c=x['c']; n=len(c); d=len(v)
    require(type(u) is list and type(c) is list and len(u)==n and 1<=n<=16 and 1<=d<=64)
    require(all(type(row) is list and len(row)==d for row in [v]+u))
    require(all(type(k) is int for row in [v]+u+[c,[a]] for k in row))
    require(r['input_sha256']==hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'input digest')
    require(r['complete'] is True,'incomplete search')
    win=r['bits']; target=r['maximum']
    require(type(win) is int and 0<=win<2**n and type(target) is int)
    signs=[2*((win>>i)&1)-1 for i in range(n)]
    physical=sum((v[j]+sum(row[j]*s for row,s in zip(u,signs)))**2 for j in range(d))
    allowance=a+sum(s*h for s,h in zip(signs,c))
    require(physical-allowance**2==target==r['witness_score'],'witness score')
    guard=a-sum(abs(k) for k in c)
    require(r['guard']==guard and r['verdict']==('PASS' if guard>=0 and target<=0 else 'FAIL'),'guard or verdict')
    # Recover the signed Gram matrix coordinate by coordinate. Each node
    # rebuilds its active fields from the fixed signs, no reversible updates.
    P=[v]+u; vals=[a]+c
    G=[[sum(z*y for z,y in zip(row,other))-b*e for other,e in zip(P,vals)] for row,b in zip(P,vals)]
    diagonal=sum(G[i][i] for i in range(n+1))
    J=[[2*z for z in row[1:]] for row in G[1:]]
    states=[(0,0)]; seen=peak=checks=0
    count=dict(split=0,forced=0,tail=0,absolute=0,charged=0,symmetry=0,flat=0)
    while states:
        fixed,bits=states.pop();seen+=1
        peak=max(peak,1+fixed.bit_count())
        active=[i for i in range(n) if fixed>>i&1==0]
        frozen=[(i,1 if bits>>i&1 else -1) for i in range(n) if fixed>>i&1]
        base=diagonal
        for i,t in frozen:
            base+=t*(2*G[0][1+i]+sum(J[i][j]*s for j,s in frozen if j<i))
        h={i:2*G[0][i+1]+sum(J[i][j]*s for j,s in frozen) for i in active}
        raw=src.read(1); require(len(raw)==1,'truncated tree'); token=raw[0]
        m=len(active);require(m>0)
        if m>2:checks+=m*(m-1)//2
        if token==64:
            require(m<=2);count['tail']+=1
            for s in product((-1,1),repeat=m):
                require(base+sum(h[i]*t for i,t in zip(active,s))+
                        (J[active[0]][active[1]]*s[0]*s[1] if m==2 else 0)<=target,'terminal')
        elif token in (65,66):
            count['absolute' if token==65 else 'charged']+=1
            left={i:abs(h[i]) for i in active}
            ub=base+sum(left.values())
            for i in active:
                for j in active:
                    if j>=i:break
                    e=J[i][j];ub+=abs(e)
                    if token==66 and e*h[i]*h[j]<0:
                        inc=min(abs(e),left[i],left[j])
                        left[i]-=inc;left[j]-=inc;ub-=2*inc
            require(ub<=target,'bad upper')
        elif token==67:
            count['flat']+=1
            require(base+component_sum(active,h,J)<=target,'component maximum')
        else:
            i=token&15
            require(i in active,'repeated decision')
            preferred=1 if token&16 else -1
            if token<32:
                count['forced']+=1
                require(preferred*h[i]>=sum(abs(J[i][j]) for j in active if i!=j),'unsupported dominance')
            elif token<64:
                count['split']+=1
                states.append((fixed|1<<i,bits|(int(preferred<0)<<i)))
            elif 80<=token<96:
                count['symmetry']+=1
                require(not any(h.values()),'unsupported symmetry')
            else:raise ValueError('unknown token')
            states.append((fixed|1<<i,bits|(int(preferred>0)<<i)))
    require(src.read(1)==b'','trailing data')
    require(all(type(r[k]) is int and r[k]==i for k,i in count.items()),'counters')
    require(r['peak_prefixes']==peak<=max(1,n-1) and r['nodes']==seen and r['edge_visits']==checks,'tree size')
    return True

def main(cases,replies,directory):
    folder=Path(directory)
    ids=set()
    with open(cases) as a,open(replies) as b:
        for idx,(q,r) in enumerate(zip(a,b,strict=True),1):
            x=obj(q); require(x['id'] not in ids,'duplicate id'); ids.add(x['id'])
            with (folder/('%06d.tree'%idx)).open('rb') as stream: verify(x,obj(r),stream)
    require(ids and len(list(folder.iterdir()))==len(ids),'tree inventory')
    print('Verified',len(ids),'exact certificates')
if __name__=='__main__': main(*sys.argv[1:])
