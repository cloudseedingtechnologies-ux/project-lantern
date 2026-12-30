"""Independent synthetic controls compiled from the existing published constructions."""
from pathlib import Path
from hashlib import sha256
import struct,lzma,json,sys
HERE=Path(__file__).resolve().parent
NAMES=('zero','group_cancellation','single_key','opposite_endpoints','full_span',
       'eight_escapes','maximum','six_mark_balanced','six_mark_distinct','six_mark_shared',
       'six_mark_masked','prior_narrow')


def pack(rows):
    result=b''.join(struct.pack('<5h',*v)for v in rows)
    if len(result)!=20480:raise ArithmeticError('length')
    return result


def construct():
    # Needed only when explicitly regenerating the optional fixture file.
    sys.path[:0]=[str(HERE.parent/'refill_review'),str(HERE.parent/'peak_review')]
    from controls import maximum,escapes
    from low_mark import example
    from raw_cases import low_marks,witness
    z=[]
    z.append(bytes(20480))
    z.append(pack((i%257-128,128*s,127*s,-128*s,s)for i in range(1024)for s in (-1,1)))
    z.append(pack([(0,128,-128,1,0)]*2048))
    z.append(pack((128*s,-128*s,s,0,128)for i in range(1024)for s in (1,-1)))
    z.append(pack(((67*i+13)%257-128,*[(i*47*j+11*i+j)%257-128 for j in range(1,5)])for i in range(2048)))
    z.extend([escapes(),maximum(),example(),low_marks.data(copies=1),low_marks.data(copies=4)])
    z.append(pack((k,x,0,0,0)for k,x,*_ in struct.iter_unpack('<5h',low_marks.data(copies=1))))
    z.append(witness.pair()[0])
    return z


def cases():
    body=lzma.decompress((HERE/'controls.xz').read_bytes())
    if len(body)!=len(NAMES)*20480:raise ArithmeticError('length')
    if len(set(body[i:i+20480]for i in range(0,len(body),20480)))!=len(NAMES):
        raise ArithmeticError('duplicate')
    for j,name in enumerate(NAMES):yield name,body[20480*j:20480*(j+1)]


if __name__=='__main__':
    data=construct()
    if len(sys.argv)>1 and sys.argv[1]=='--new':
        with (HERE/'controls.xz').open('xb')as f:f.write(lzma.compress(b''.join(data),preset=3))
    for (k,d),v in zip(cases(),data,strict=True):
        if d!=v:raise ArithmeticError(k)
        print(k,sha256(d).hexdigest())
