"""Synthetic producer. A deterministic calculation over bounded, dyadic fixtures."""
import struct

def run(binary, dense):
    values = [v/256 for v in struct.unpack('<256h', binary)]
    result = []
    for j in range(64):
        a,b,c = (values[k*64+j] for k in range(3))
        if dense:
            y = round(((4*a+2*b+c)/7)*65536)/65536
        else:
            x,z = [round(t*64)/64 for t in (a,b)]
            coeff = 255/256
            inverse = int(65536/(4+coeff))/65536
            hot = round(4*x*inverse*16384)/16384
            cold = round(coeff*z*inverse*8192)/8192
            y = round((hot+cold)*4096)/4096
        result.append(y)
    return struct.pack('<64e', *result)

