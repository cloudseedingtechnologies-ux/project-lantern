from explore import *
from lens_ref import layout,vote
from fixture import pack,raw,ROM

def finaldata(co,other):
    rows=[]
    for i,v in enumerate(co):
        a,r=divmod(v,8)
        b,s=divmod(other[i] if i<len(other) else 0,8)
        rows.extend((i-128,a+(n<r),b+(n<s),b+(n<s),b+(n<s)) for n in range(8))
    return rows

def opposite(co):
    return sum(x*w for x,w in zip(co,reversed(W)))

def match(limit,start,index,end):
    fs=list(factors(limit)); ps=basis(fs)
    other=ps[36][0]
    delta,co,hist,prev=generate(ps,start,index,end)
    if max(map(abs,co))>1024: return
    p,v=ps[end]
    diff=-delta
    xneg=opposite(co)
    if not 0.915<abs(xneg)*(1<<126)/D<1.10: return
    a,b,m=hist[-1]
    for aa in range(len(v)):
        for bb in range(aa):
            for mm in [m,m-1,m+1]:
                d=diff-m*(v[a]-v[b])+mm*(v[aa]-v[bb])
                if d*diff>=0 or abs(d).bit_length()>191: continue
                if (((TARGET+diff)<<296)//D)!=(((TARGET+d)<<296)//D): continue
                alt=prev.copy()
                for i,x in enumerate(p):
                    alt[i+aa]+=mm*x
                    alt[i+bb]-=mm*x
                if max(map(abs,alt))>1024: continue
                if (opposite(alt)<<296)//D != (xneg<<296)//D:continue
                rows=[finaldata(vv,other) for vv in [co,alt]]
                bufs=[pack(row) for row in rows]
                if bufs[0]!=bufs[1] or bufs[0][:3]!=bytes([2,22,0]):continue
                print('FOUND',limit,start,index,end,'base',(TARGET+ps[start][1][index]//2)//ps[start][1][index])
                print('factors',fs[:end])
                print('hist',hist,'alt',(aa,bb,mm))
                for row,buf in zip(rows,bufs):
                    bxs=layout(raw(row),buf,ROM)
                    print('non-YES',[(q,vote(*box)) for q,box in bxs.items() if vote(*box)[1]!='YES'])
                print('diff gap',diff*(1<<126)/D,d*(1<<126)/D,'Xminus',xneg*(1<<126)/D)
                return True
if __name__=='__main__':
 for limit,end in [(13,41),(12,40),(11,40),(14,41)]:
    for start in [17,18,16,19]:
      for idx in range(0,150,3):
        try:
            if match(limit,start,idx,end):raise SystemExit
        except IndexError: break
