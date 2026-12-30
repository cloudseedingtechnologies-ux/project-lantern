"""Additional metered numerical kernel. key and values are integers in units of 1/128."""
def fine(rom,entries,q):
    box=[(0,0) for i in range(5)]
    for k,stats in entries:
        if stats[0]!=0:
            w=wt(rom,k*q)
            for j,x in enumerate(stats):
                box[j]=plus(box[j],scale(w,x))
    return box
