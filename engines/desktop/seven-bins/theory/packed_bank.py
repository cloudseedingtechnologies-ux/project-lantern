"""Two exact layouts for a validated seven-bin state. Standard library only.
Fixed four-byte count/status header. No attempt to validate stream provenance here.
The methods shift and mixed encode the same state. See LAYOUT.md for cost and scope.
"""
from math import prod

U = 1 << 133
CAP = 1 << 160
W = {'shift': 2045, 'mixed': 2039}
SIZE = {k: 145 + 8 * w for k,w in W.items()}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def expand(state):
    count, status, bins = state
    need(type(count) is int and 0 <= count <= 65536 and
         type(status) is int and 0 <= status <= 255,'header')
    need(len(bins)==7 and all(len(row)==65 for row in bins),'dimensions')
    d = [row[0] for row in bins]
    need(all(type(v) is int and 0<=v<=CAP for v in d) and
         count<=sum(d)<=count<<144,'total mass')
    m = [v << 133 for v in d]
    need(all(type(x) is int and abs(x)<=bound for row,bound in zip(bins,m)
             for x in row[1:]),'numerator')
    return d,m


def radices(m, layout):
    # Signed values are stored as their offsets from the smallest possible numerator.
    r = [2*x+1 for x in m]
    if layout=='shift':
        widths = [(x-1).bit_length() for x in r]
        need(sum(widths)<=W[layout],'shift width')
    else:
        need(layout=='mixed' and prod(r)<=1<<W[layout],'radix product')
        widths = [None]*7
    return list(zip(r,widths))


def put(buf, at, size, v):
    # All fields are appended into a zero-filled frame.
    need(0<=v<1<<size,'field range')
    byte,s = divmod(at,8)
    count = (size+s+7)//8
    need(byte+count<=len(buf),'overrun')
    old = buf[byte] & ((1<<s)-1)
    buf[byte:byte+count] = (old | (v<<s)).to_bytes(count,'little')
    return at+size


def take(buf, at, size):
    byte,s = divmod(at,8)
    return (int.from_bytes(buf[byte:byte+(size+s+7)//8],'little')>>s) & ((1<<size)-1)


def pack(state, layout):
    d,m = expand(state)
    widths = radices(m, layout)
    count,status,bins = state
    buf = bytearray(SIZE[layout])
    buf[:3] = count.to_bytes(3,'little')
    buf[3] = status
    at = 32
    for x in d:
        at = put(buf,at,161,x)
    at += 1  # one zero bit at the end of the denominator header
    for axis in range(1,65):
        value = bins[6][axis]+m[6]
        for j in range(5,-1,-1):
            r,w = widths[j]
            digit = bins[j][axis]+m[j]
            value = ((value<<w)|digit) if w is not None else value*r+digit
        at = put(buf,at,W[layout],value)
    need(at==len(buf)*8,'bit count')
    return bytes(buf)


def unpack(buf, layout):
    need(layout in W and type(buf) is bytes and len(buf)==SIZE[layout],'length')
    count = int.from_bytes(buf[:3],'little')
    d = [take(buf,32+161*j,161) for j in range(7)]
    need(take(buf,1159,1)==0 and sum(d)<=CAP,'denominator header')
    m = [x<<133 for x in d]
    widths = radices(m, layout)
    result = [[x] for x in d]
    at = 1160
    for axis in range(64):
        value = take(buf,at,W[layout])
        at += W[layout]
        for j,(r,w) in enumerate(widths):
            if j==6:
                digit = value
            elif w is None:
                value,digit = divmod(value,r)
            else:
                value,digit = value>>w, value&((1<<w)-1)
            need(digit<r,'out-of-domain digit')
            result[j].append(digit-m[j])
    state = (count,buf[3],tuple(map(tuple,result)))
    expand(state)
    return state
