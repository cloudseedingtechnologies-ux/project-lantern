"""Post-commit stressor. A moving BF16 target exactly on an accuracy sphere.
It also has two adjacent variants. The solver sees only the bank and tick.
"""
A=1<<149
def rows(sign=0,reverse=False,scale=0):
    # circle z=(1,0), D=99(1+x)(1+x^2).
    # Adding sign * 2^-144 to N2 breaks the identity in either direction.
    out=[]
    for b,(v,w) in enumerate([(110,0),(110,20),(90,20),(90,0)]):
        if reverse:b=6-b
        out.append((0,b,[0]*62+[v<<scale,w<<scale],1))
        out.append((0,b,[0]*64,98))
    if sign:
        # halve one of the zero rows repeatedly, preserving its mass exactly
        out[1]=(0,out[1][1],[0]*64,97)
        for j in range(1,145):out.append((-j,out[1][1],[0]*64,1))
        out.append((-144,out[1][1],[0]*63+[1+(32768 if sign<0 else 0)],1))
    return out
def cases():
    for t in (A,A//2,1,A-1,A//3,A*17//37):
        for neg in [False,True]:
            for k in [-1,0,1]:
                for scale in (0,1):
                    yield 'curve',str(k)+'_'+str(scale),-t if neg else t,rows(k,neg,scale)
