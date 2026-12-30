import charge_gate as gate,branch
def diagnostic(x,f,mask,pk,q,meter=None):
    op=meter.op if meter else (lambda k,*a:gate.OPS[k](*a))
    req=[];words=[]
    bias=op('Sub',op('LShift',1,op('Sub',f,1)),1)
    for i,t in enumerate(x):
        if op('BitAnd',mask,op('LShift',1,i)):words.append(0);continue
        u=op('abs',t)
        n=op('RShift',op('Add',op('Add',u,bias),op('BitAnd',op('RShift',u,f),1)),f)
        dist=op('abs',op('Sub',u,op('LShift',n,f)))
        if op('Gt',n,10) or op('GtE',op('Add',dist,2),op('Add',bias,1)):raise ArithmeticError('uncertain negative cell')
        if op('LtE',u,2):req.append(i)
        words.append(op('Add',n,32768) if op('Lt',t,0) else n)
    if req:
        if meter:meter.debit('rom')
        step=op('RShift',branch._step(op('abs',q)),176)
        rev=op('Lt',q,0)
        signed=[0]*4
        w=op('LShift',1,480)
        if isinstance(pk,list):
            table=[[0]*4]*257
            for key,t in pk:table[key]=t[1:]
            aux=b''.join(v.to_bytes(3,'little',signed=True) for row in table for v in row)
        else:aux=pk[8192:11776]
        for i in range(257):
            j=12*(256-i if rev else i)
            for lane in req:
                k=j+lane*3
                val=int.from_bytes(aux[k:k+3],'little',signed=True)
                signed[lane]=op('Add',signed[lane],op('Mult',val,w))
            w=op('RShift',op('Mult',w,step),480)
        for lane in req:
            if op('LtE',op('abs',signed[lane]),1<<64):raise ArithmeticError('uncertain zero sign')
            words[lane]=32768 if op('Lt',signed[lane],0)else 0
    return tuple(words)
