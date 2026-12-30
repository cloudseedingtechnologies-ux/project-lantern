"""All numerical expressions in these functions are metered using the pinned instrument."""
def ordinary(X,mask):
    if mask==15:
        return 'YES',(0,0,0,0),0
    top=max(abs(X[0]),abs(X[1]),abs(X[2]),abs(X[3]))
    if top+2<=1<<101:
        return 'IMPOSSIBLE',(),top
    if top>=15<<102:
        words=[]
        for j,h in enumerate(X):
            if mask & (1<<j):
                words.append(0)
                continue
            x=abs(h)
            lev=max(0,x.bit_length()-110)
            s=lev+102
            m=(x+((1<<(s-1))-1)+((x>>s)&1))>>s
            word=(lev<<7)+m
            if h<0 and word!=0:
                word=word+32768
            words.append(word)
        return 'YES',tuple(words),top
    return 'MORE',(),top

def factor(X,mask):
    words=[]
    A=0
    bias=(1<<497)-1
    for j,h in enumerate(X):
        if mask & (1<<j):
            words.append(0)
            continue
        x=abs(h)
        m=(x+bias+((x>>498)&1))>>498
        if h<0 and m!=0:
            words.append(m+32768)
        else:
            words.append(m)
        e=10*(x-(m<<498))
        A=A+(e-x)*(e+x)
    margin=1073<<498
    if A<=-margin:
        return 'YES',tuple(words),A
    if A>margin:
        return 'IMPOSSIBLE',tuple(words),A
    return 'MORE',tuple(words),A
