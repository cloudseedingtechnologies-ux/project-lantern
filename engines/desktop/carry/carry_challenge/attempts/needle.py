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

def needle(h,width,mode,margin,sym,k=9,sgn=1,bias=1):
 p=center(list(prep(h)),width)
 counts=[max(1,(abs(x)+margin+127)//128) for x in p[:width//2]]
 if sum(counts)>1024:return
 for i in range(width//2+sum(counts)-1024,width//2):counts[i]+=1
 counts=counts+counts[::-1]
 D=measure(counts)
 cap=[128*c for c in counts]
 H=mass(h)
 R=H*Q//(D>>126)
 if sym:
    ftarget=(D>>127)-(H*bias//3)
    u=1;v=1
 else:
    ftarget=(D>>127)-H//3
    u=0;v=1
 ceiling=[w-max(u*-x,v*x) for w,x in zip(cap,p)]
 lower=[-w-min(u*-x,v*x) for w,x in zip(cap,p)]
 f,F,res=fit_ring(ceiling,ftarget,round(depth(h))+6,False,mode,lower)
 acc=-log2(abs(res)/Q)
 print('f',round(depth(h),3),width,mode,margin,sym,len(f),round(acc,2),flush=True)
 if abs(res)*6>=H:return
 e=(Q*(ftarget-res)//(D>>126))-Q//2
 l=e-u*R;r=e+v*R
 if not l<0<r:return
 mid=(297*l-303*r)*(-1)//2
 goal=100*k*k*Q*Q-(3*99*99*Q*Q)//4+99*mid*Q
 xtarget=(100*k*Q+sgn*isqrt(goal))*(D>>126)//(99*Q)
 x,X,xres=fit_ring(cap,xtarget,round(depth(h))+5,False,mode)
 j=(xtarget-xres)*Q//(D>>126)
 y=99*((3*Q*Q)//4+j*j)-200*k*j*Q+100*k*k*Q*Q
 excess=[y+297*l*Q+297*l*l,y-303*r*Q+297*r*r]
 print('x',len(x),round(-log2(abs(xres)/Q),2),*(round(s/(Q*R),4) for s in excess),flush=True)
 if excess[0]*excess[1]<0:
    print('OK',tag(h),width,mode,margin,sym,k,sgn,bias,(f,x),flush=True);return True
if __name__=='__main__':
 for sym in (True,False):
    seen=set()
    for h,deg,g,e,peak in sorted(candidates(sym,350,409),key=lambda t:t[3]/(t[2]-317)):
        if int(g)//5 in seen or e>1300:continue
        seen.add(int(g)//5)
        for mode in (1,0):
            if needle(h,max(deg+1,1200),mode,64,sym):break
