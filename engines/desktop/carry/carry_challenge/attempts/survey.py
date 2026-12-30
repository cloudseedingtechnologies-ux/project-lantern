from math import log2,sinh

def profile(h):
    p=[1]
    for k in h:
        p=[x-y for x,y in zip([0]*k+p,p+[0]*k)]
    return p
def depth(h):return -sum(log2(2*sinh(i/1024)) for i in h)
def parse(s):return [i for i,n in enumerate(s.rstrip('0'),1) for _ in range(int(n))]
def get(f="depth.txt",order=92):
    return max((parse(w[-1]) for w in map(str.split,open(f)) if int(w[0])==order),key=depth)
if __name__=="__main__":
 for k in range(14,96,4):
    h=[i for L in (k//2,round(k*.309),k-k//2-round(k*.309)) for i in range(1,L+1)]
    p=profile(h)
    print(k,sum(h),round(depth(h)),max(p),int(sum(v*v for v in p)**.5))
 h=get();p=profile(h)
 for j in range(0,560,50):
    regs=p[len(p)//2+j:len(p)//2+j+50]
    print(j,max(map(abs,regs)),sum(abs(v) for v in regs)//len(regs),sum(1 for v in regs if abs(v)>128),sum((abs(v)+127)//128 or 1 for v in regs))
