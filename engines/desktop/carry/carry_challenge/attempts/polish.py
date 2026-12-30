exec(open('super.py').read().split("\nif __name__=='__main__'")[0])
from math import isqrt
def candidates(odd,lo=400,hi=470):
    for h,deg,F,l2,peak in library:
        if len(h)%2!=odd or deg%2==0 or deg>1900:continue
        if not lo<=-log2(F)<hi:continue
        yield h,deg,round(-log2(F),2),l2,peak

def count_pair(h,d,width,margin=40):
 p=center(list(prep(h)),width)
 z=center(list(prep(d)),width)
 counts=[max(1,(max(abs(a),abs(b))+margin+127)//128) for a,b in zip(p[:width//2],z)]
 if sum(counts)>1024:return p,z,counts,2*sum(counts)
 if 1024-sum(counts)<=width//2:
    for i in range(width//2+sum(counts)-1024,width//2):
        counts[i]+=1
 else: raise ValueError()
 return p,z,counts+counts[::-1],2048

def select(lo,hi,margin=40):
 hlist=list(candidates(0,lo,hi));dlist=list(candidates(1,375,452))
 options=[]
 for h,dh,gh,eh,ph in hlist:
    p=prep(h)
    if sum(max(1,(abs(x)+margin+127)//128) for x in p)>2048: continue
    for d,dd,gd,ed,pd in dlist:
        width=max(dh,dd)+1
        if ed>1800 or eh>3500:continue
        _,_,_,n=count_pair(h,d,width,margin)
        if n>2048:continue
        options.append((gh/2+gd,gh,gd,width,eh,ed,tag(h),tag(d)))
 return sorted(options,reverse=True)

def trial(h,d,width,margin=40,mode=1):
 p,z,counts,num=count_pair(h,d,width,margin);assert num==2048
 D=measure(counts)
 unit=D>>126
 cap=[128*c for c in counts]
 H=mass(h)*Q//unit
 root=isqrt(H*Q)
 fhi=[min(a//2,a-b) for a,b in zip(cap,p)]
 flo=[max(-a//2,-a-b) for a,b in zip(cap,p)]
 def solve(hi,goal,bits,lo=None,part=''):
    start=time.monotonic()
    rec,pr,res=fit_ring(hi,goal,bits,False,mode,lo)
    print('solved',part,len(rec),round(-log2(abs(res)/Q),2),'bits goal',bits,'elapsed',round(time.monotonic()-start,2),flush=True)
    return rec,pr,(goal-res)*Q//unit
 bits=round((depth(h)+115)/2)+5
 a,A,f=solve(fhi,unit*60//99,bits,flo,'f')
 if abs(f-60*Q//99)>root//8:return
 b,B,g=solve([w-abs(v) for w,v in zip(cap,z)],unit*300//99+unit*root//(3*Q),bits,None,'g')
 u=f-60*Q//99
 v=g-300*Q//99
 if abs(v-root//3)>root//6:return
 budget=80*H*Q//99-4*u*u-(u+H)**2-v*v
 if budget<=0:return
 xgoal=unit*300//99+unit*isqrt(budget)//Q
 c,C0,x=solve(cap,xgoal,round(depth(d))+7,None,'x')
 w=x-300*Q//99
 L=mass(d)*Q//unit
 for s in (-1,1):
    diff=w*w-budget+(v+s*L)**2-v*v
    print('score approx',s,1 if diff>0 else -1,round(-log2(abs(diff)/Q**2),3))
 if abs(w*w-budget+L**2)<2*v*L:
    print('OK',tag(h),tag(d),width,margin,mode,(a,b,c),flush=True)
    return True

def staged(h,d,width,margin=30,mode=1,bias=7):
 p,z,counts,num=count_pair(h,d,width,margin)
 if num!=2048:return False
 D=measure(counts)
 unit=D>>126
 cap=[128*c for c in counts]
 H=mass(h)*Q//unit
 root=isqrt(H*Q)
 fhi=[min(a//2,a-b) for a,b in zip(cap,p)]
 flo=[max(-a//2,-a-b) for a,b in zip(cap,p)]
 def solve(hi,goal,bits,lo=None,part=''):
    start=time.monotonic()
    rec,pr,res=fit_ring(hi,goal,bits,False,mode,lo)
    print('solved',part,len(rec),round(-log2(abs(res)/Q),2),'bits goal',bits,'elapsed',round(time.monotonic()-start,2),flush=True)
    return rec,pr,(goal-res)*Q//unit
 bits=round((depth(h)+115)/2)
 a,A,f=solve(fhi,unit*60//99,bits+4,flo,'f')
 u=f-60*Q//99
 budget0=80*H*Q//99-4*u*u-(u+H)**2
 if budget0<=0:return
 ideal=isqrt(budget0)
 b,B,g=solve([w-abs(v) for w,v in zip(cap,z)],unit*300//99+unit*(ideal-(root>>bias))//Q,bits+bias+1,None,'g')
 v=g-300*Q//99
 budget=budget0-v*v
 if budget<=0 or v<0:return
 xgoal=unit*300//99+unit*isqrt(budget)//Q
 c,C0,x=solve(cap,xgoal,round(depth(d))+5-bias//2,None,'x')
 w=x-300*Q//99
 L=mass(d)*Q//unit
 for s in (-1,1):
    diff=w*w-budget+(v+s*L)**2-v*v
    print('score approx',s,1 if diff>0 else -1,round(-log2(abs(diff)/Q**2),3))
 if abs(w*w-budget+L**2)<2*v*L:
    print('OK',tag(h),tag(d),width,margin,mode,bias,(a,b,c),flush=True)
    return True

if __name__=='__main__':
    from random import Random
    rng=Random(22511)
    options=[]
    for fname,order in [('depth.txt',92),('room.txt',94),('room.txt',96),('room.txt',98),('room.txt',100),('spread.txt',96),('slope.txt',102)]:
        h=tuple(get(fname,order))
        for d,dd,gd,e,peak in candidates(1,408,437):
            width=max(sum(h),dd)+1
            if width>sum(h)+96 or peak>140:continue
            margin=next((m for m in (56,44,35,28,22,18) if count_pair(h,d,width,m)[-1]==2048),-1)
            if margin<0 or depth(h)/2+gd<684:continue
            options.append((h,d,width,margin))
    rng.shuffle(options)
    print('filtered',len(options),flush=True)
    for h,d,width,margin in options[:110]:
        m=max(10,margin-rng.randrange(17))
        print('trial',len(h),round(depth(h),2),len(d),round(depth(d),2),width,m,flush=True)
        staged(h,d,width,m,1,rng.randrange(21,35))
