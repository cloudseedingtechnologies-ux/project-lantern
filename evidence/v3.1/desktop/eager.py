"""EagerReuse. Eagerly seal all signed addresses, identical to Zero102."""
import relay
import side
import compact

INIT_CREDITS=1316
PUBLIC_BYTES=1328
_STEPS=compact.steps()

def _constant(g,lane,t,sg,flags):
    # Call only at an exact Q250 contact. Charge two comparisons on every call.
    flag=flags[lane]
    if flag==-1:
        flag=side._same(g,lane,t,sg)
        flags[lane]=flag
    return flag==1

def _ordinary(g,d,nums,step,orient,mask,flags):
    # Local high totals belong to one signed address, including its orientation.
    upper=None
    fields=[]
    for lane,n in enumerate(nums):
        x=(n<<228)//d
        t=side._contact(x)
        if t:
            sg=-1 if n<0 else 1
            delta=(abs(n)<<127)-t*d
            if abs(delta)>d>>109:
                move=(delta>0)-(delta<0)
            elif delta==0 and _constant(g,lane,t,sg,flags):
                move=0
            else:
                if upper is None:
                    upper=side._upper(g,step,orient)
                den=upper[0]
                gap=(abs(upper[lane+1])<<127)-(((t*(den>>328))<<328)+t*(den&relay._HALF))
                if abs(gap)<=den>>512:
                    fields.append(x)
                    continue
                move=1 if gap>0 else -1
            x=sg*((t<<101)+move)
        fields.append(x)
    if max(map(abs,fields)) < 15<<102:
        return fields
    for j,x in enumerate(fields):
        if mask>>j&1 or abs(x)>1:
            continue
        v=nums[j]
        if (abs(v)<<126)<=d>>110:
            if upper is None:
                upper=side._upper(g,step,orient)
            v=upper[j+1]
            if (abs(v)<<126)<=upper[0]>>513:
                continue
        fields[j]=1 if v>0 else -1
    return fields

def seal(raw):
    """Validate a 20,480-byte physical stream and construct its 15,872-byte packet."""
    g=relay._group(raw)
    mask=sum(1<<i for i in range(4) if not any(row[i+1] for row in g))
    result=bytearray(15872)
    if mask==15:
        for j in range(0,8192,256):
            result[j]=15
        return bytes(result)
    flags=[-1]*4
    pairs=list(relay._pair(g))
    base=tuple(x<<251 for x in g[128])
    for m,step in enumerate(_STEPS,1):
        row=compact.row(m,step)
        values=relay._both(row,pairs,base)
        del row
        for sign,(d,num) in zip((-1,1),values):
            peak=max(map(abs,num))
            marked=d<=(peak<<128) and (peak<<126)<(d<<4)
            if marked:
                centers=relay._precise(g,step,sign)
            else:
                centers=_ordinary(g,d,num,step,sign,mask,flags)
            off=(m-1)*512+256*(sign>0)
            result[off]=mask
            result[off+1]=marked
            for i,x in enumerate(centers):
                j=off+2+63*i
                result[j:j+63]=x.to_bytes(63,'little',signed=True)
    return bytes(result)

def charge(raw):
    """Numerical seal credits. Excludes one process initialization and online reads."""
    import eager_meter
    return eager_meter.measure(raw)['credits']
