"""Direct scalar read, immutable CR35 buffer previously checked by bind().
Supports the frozen encoder's length envelope, no auxiliary table or cache.
Each call returns (verdict, tuple of four signed BF16 words).
"""
from struct import unpack_from

def get(blob, addr):
    if type(addr) is not int or not 0 <= addr < 3072:
        raise ValueError('address')
    i,q = addr>>5,addr&31
    d = 40 + 2*i
    j = blob[d]|(blob[d+1]<<8)
    start = 232 + (j & 32767)
    end = 232 + (blob[d+2]|((blob[d+3]&127)<<8)) if i<95 else len(blob)
    if j & 32768:
        no = blob[start+(q>>3)] & (1<<(q&7))
        start += 4
    else:
        no = 0
    if not (0 < end-start <= 254 and end <= len(blob)):
        raise ValueError('record span')
    # One bulk read replaces the prior per-field byte slices.
    bits = int.from_bytes(blob[start:end],'little')
    left = (end-start)*8
    out = []
    for _ in (0,1,2,3):
        coded = bits & 1
        left -= 1
        bits >>= 1
        if not coded:
            out.append(0)
            continue
        pos = 0
        while pos<32:
            n = (bits & 31)+1
            k = (bits>>5)&15
            m = (bits>>9)&3
            if pos+n>32 or (m>=2 and n<2):
                raise ValueError('partition')
            length = (26,26,41,41)[m] + (n-(0,1,2,2)[m])*k
            t = q-pos
            if 0<=t<n:
                a = (bits>>11)&32767
                if not m:
                    y = a + ((bits>>(26+t*k))&((1<<k)-1))
                elif not t:
                    y = a
                elif m==1:
                    y = a
                    if k==1:
                        y -= ((bits>>26)&((1<<t)-1)).bit_count()
                    elif k:
                        residual = (bits>>26)&((1<<(k*t))-1)
                        mask = (1<<k)-1
                        while residual:
                            z = residual & mask
                            y += (z>>1)^-(z&1)
                            residual >>= k
                else:
                    b = (bits>>26)&32767
                    if m==2:
                        if t==n-1:
                            y = b
                        else:
                            z = (bits>>(41+(t-1)*k)) & ((1<<k)-1)
                            y = a + ((b-a)*t + (n-1)//2)//(n-1) + ((z>>1)^-(z&1))
                    else:
                        # Twice summing second differences is a triangular weighted sum.
                        y = a + (b-a)*t
                        if t>1 and k:
                            t -= 1
                            residual = (bits>>41)&((1<<(k*t))-1)
                            mask = (1<<k)-1
                            while residual:
                                z = residual & mask
                                y += t * ((z>>1)^-(z&1))
                                residual >>= k
                                t -= 1
                if not 0<=y<32768:
                    raise ValueError('lane')
                out.append(49151-y if y<16384 else y-16384)
            pos += n
            left -= length
            bits >>= length
    if not 0<=left<8 or bits:
        raise ValueError('record padding')
    return ('IMPOSSIBLE' if no else 'YES',tuple(out))
