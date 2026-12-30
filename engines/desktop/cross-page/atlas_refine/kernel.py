"""Q344 normalization at seal and normalized-coordinate judgements online.

Instrument all functions through the pinned integer operation meter. Physical
targets y_i=N_i/(128 D) are enclosed by [lo_i,hi_i]/scale. No mass is stored.
"""
BIAS = 1 << 53
FIELD = (1 << 54) - 1
RADIUS = (1 << 31) + 1


def normalize(d,values,mask):
    # Seal only. Reserve unsigned code zero for the exact grouped witness.
    # The exponent uses a strict threshold to keep rounded magnitudes < BIAS.
    a,b,c,f = values
    largest = max(max(abs(a),abs(b)),max(abs(c),abs(f)))
    limit = (d<<54)-d-1
    e = min(187,limit.bit_length()-largest.bit_length()+6)
    if (largest<<(e-6))>limit:
        e = e-1
    shift = e-6
    twice = d<<1
    packed = 0
    for j in (3,2,1,0):
        t = ((values[j]<<shift)+d)//twice
        code = t+BIAS
        if mask & (1<<j):
            code = 0
        packed = (packed<<54)+code
    return packed,e


def unpack_y(packed,e):
    scale = 1<<(e+32)
    y = []
    nonzero = False
    for j in range(4):
        code = packed & FIELD
        packed = packed>>54
        if code==0:
            y.append((0,0))
        else:
            nonzero = True
            t = (code-BIAS)<<32
            y.append((t-RADIUS,t+RADIUS))
    return scale,y,nonzero


def vote_y(scale,y):
    # The same proposed word must pass at all corners. By separability,
    # maximize the difference of squares independently per coordinate.
    words = []
    gap = 0
    for l,h in y:
        w = nearest((l+h)<<132,scale)
        words.append(w)
        z = scale*lift(w)
        x = l<<133
        u = h<<133
        dx = 10*(x-z)
        du = 10*(u-z)
        gap = gap + max(dx*dx-x*x,du*du-u*u)
    return tuple(words),gap<=0


def exclude_y(scale,y,words,nonzero):
    # Nearest midpoint residual is a lower bound on all competing midpoint
    # residuals. Subtract the full midpoint-to-endpoint radius before squaring.
    if nonzero==False:
        return False,False
    gap = 0
    tiny = True
    for (l,h),w in zip(y,words,strict=True):
        upper = max(abs(l),abs(h))<<133
        if (upper<<1)>scale:
            tiny = False
        p = abs(((l+h)<<132)-scale*lift(w))
        lower = 10*max(0,p-((h-l)<<132))
        gap = gap + (lower*lower-upper*upper)
    return tiny,gap>0
