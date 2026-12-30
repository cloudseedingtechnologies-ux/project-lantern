"""Optional small-branch exclusion test for an open, near BF16 vector.
Uses only the original oriented bank and the authenticated proposal and coefficients.
The bin selection is a heuristic. The polynomial identity alone carries the proof.
"""
def witness(bank,T,words,f,near):
    if not T or near is not True or not any(f):
        return None
    rows=bank if T>0 else bank[::-1]
    use=[]
    for i,w in enumerate(words):
        if w:continue
        # Even zero wins a tie with either minimal subnormal.
        if any((abs(r[i+1])<<1)>r[0] for r in rows):
            if len(use)==7:return None
            use.append(i)
    if not use:return None
    p=[0]*13
    for lane in use:
        for j,r in enumerate(rows):
            x=r[lane+1]
            for k in range(j+1):
                p[j+k]+=(x*rows[k][lane+1])<<(j!=k)
    if all(x==(-99)*y for x,y in zip(f,p,strict=True)):
        return tuple(use)
    return None

def complete(record,T,bank):
    if record[1]!='HOLD' or record[-1] is None:return record[1],None
    proof=witness(bank,T,record[0],record[6],record[3])
    return ('NO',proof) if proof else ('HOLD',None)
