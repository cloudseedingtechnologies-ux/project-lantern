"""Choose a few pages to keep as vectors and compress the rest.
An exact, inexpensive-to-check sufficient condition, given integral boxes."""
from math import isqrt
from gram import prepare,assess,pair
from heapq import nlargest

def focus(rows,limit,scale=1<<40):
    if type(limit) is not int or limit<0:raise ValueError('bad limit')
    if type(scale) is not int or scale<1:raise ValueError('bad scale')
    rows=list(rows)
    prepare(rows)
    def item(i,row):
        lo,hi,x,h=row
        n2=sum(y*y for y in x)*scale**2
        s=isqrt(n2);s+=int(s*s<n2)
        priority=(hi-lo)*max(0,s-scale*abs(h))
        return (priority,-i)
    chosen={-i for w,i in nlargest(limit,(item(i,row) for i,row in enumerate(rows))) if w}
    fixed=[0]*len(rows[0][2])
    budget=0
    box=[]
    for i,(lo,hi,x,h) in enumerate(rows):
        if i in chosen:
            box.append((lo,hi,tuple(a*scale**2 for a in x),h*scale**2))
            continue
        n2=sum(y*y for y in x)*scale**2
        s=isqrt(n2);s+=int(s*s<n2)
        q=0 if not s else max(lo*scale,min(hi*scale,scale*((lo+hi)*s-(hi-lo)*h*scale)//(2*s)))
        for j,a in enumerate(x):fixed[j]+=q*a*scale
        budget+=min(m*h*scale**2-abs(m*scale-q)*s for m in (lo,hi))
    # This is an additive constant encoded as a fixed row, not a real page.
    # The mass guard for the original rows was performed above.
    box.append((1,1,tuple(fixed),budget))
    if len(box)<=3:return pair(box)
    return assess(box,max(0,len(box)-1-3))['verdict']=='PASS'
