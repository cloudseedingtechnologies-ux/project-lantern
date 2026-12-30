"""Conditional on a validated immutable CR35 generation.
Inherited lane body from base/rapid/rapid.py is checked bit for bit.
"""
import struct
def pack(blob):
    data=blob[232:]
    flags=bytearray(12); lengths=bytearray(96); top=bytearray()
    for i in range(96):
        j=struct.unpack_from('<H',blob,40+2*i)[0]
        start=j & 32767
        end=(struct.unpack_from('<H',blob,42+2*i)[0]&32767) if i<95 else len(data)
        if i%8==0:top.extend(struct.pack('<H',start))
        if j&32768:flags[i//8]|=1<<(i%8)
        n=end-start-4*(j>>15)
        if not 0<n<=254:raise ValueError('span')
        lengths[i]=n
    return (data,bytes(top),bytes(flags),bytes(lengths))
def locate(M,addr):
    if type(addr) is not int or not 0<=addr<3072:raise ValueError('address')
    i,q=divmod(addr,32)
    g,j=divmod(i,8)
    data,top,flags,lens=M
    f=flags[g]
    s=struct.unpack_from('<H',top,2*g)[0]+sum(lens[8*g:i])+4*(f & ((1<<j)-1)).bit_count()
    return s,lens[i],(f>>j)&1,q
def get(M,addr):
    start,n,flag,q=locate(M,addr)
    data=M[0];no=0
    if flag:
        no=data[start+(q>>3)]&(1<<(q&7))
        start+=4
    end=start+n
    bits=int.from_bytes(data[start:end],'little')
    left = (end-start)*8
    out = []
    for _ in range(4):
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
            length = 26 + (n-m)*k if m<2 else 41 + (n-2)*k
            t = q-pos
            if 0<=t<n:
                a = (bits>>11)&32767
                if not m:
                    y = a + ((bits>>(26+t*k))&((1<<k)-1))
                elif not t:
                    y = a
                elif m==1:
                    y = a
                    if k:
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
