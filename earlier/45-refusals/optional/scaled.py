"""Optional offline encoding. This changes the consumer contract.
Bytes per vector: signed little-endian int16 exponent, 64 little-endian words.
The mode and row order are supplied by the pinned reference.
"""
import argparse, hashlib, json, math, struct
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = '294ecbbc462821428ae84155c2a0c3d459b22394ffcb61aa6ea287dac771d77a'
FORMATS = {'BF16':(2,7,127), 'FP32':(4,23,127), 'FP64':(8,52,1023)}

def require(test, reason):
    if not test: raise ValueError(reason)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def floor_log2(x):
    e = x.numerator.bit_length()-x.denominator.bit_length()
    return e - (x < F(2)**e)

def encode(y, mode):
    width, fraction_bits, bias = FORMATS[mode]
    require(y > 0, 'only single positive axis fixtures')
    e = floor_log2(y)
    # Exact nearest, ties to even on a normal significand in [1,2).
    significand = round(y * F(2)**(fraction_bits-e))
    if significand == 2 << fraction_bits:
        e += 1
        significand >>= 1
    require(1 << fraction_bits <= significand < 2 << fraction_bits, 'normalization')
    word = (bias << fraction_bits) + significand - (1 << fraction_bits)
    return struct.pack('<h', e) + word.to_bytes(width,'little') + bytes(63*width)

def decode(raw, mode):
    width = FORMATS[mode][0]
    require(len(raw)==2+64*width, 'frame length')
    e = struct.unpack_from('<h',raw)[0]
    def mantissa(w):
        # Exact widening for finite BF16 and FP32, then a rational conversion.
        if mode=='BF16':w = bytes(2)+w
        f = struct.unpack('<d' if len(w)==8 else '<f',w)[0]
        require(math.isfinite(f),'nonfinite mantissa')
        return F(f)
    scale = F(2)**e
    return e,[mantissa(raw[i:i+width])*scale for i in range(2,len(raw),width)]

def safe(z, interval):
    # The difference of squared sides is convex in the positive target t.
    other = sum(x*x for x in z[1:])
    return all(100*((z[0]-t)**2+other) <= t*t for t in interval)

def make_frames(trials):
    out = bytearray()
    for row, interval in trials:
        frames=[encode(t,row['mode']) for t in interval]
        require(frames[0]==frames[1],'ambiguous rounding or exponent')
        out.extend(frames[0])
    return bytes(out)

def audit(trials,data):
    pos,records,worst = 0,[],F(-1)
    counts,controls = Counter(),Counter()
    for row,bounds in trials:
        fmt,name,flag = row['mode'],row['case'],row['fallback']
        width = FORMATS[fmt][0]
        size = 2+64*width
        frame = data[pos:pos+size]
        e,z = decode(frame,fmt)
        require(safe(z,bounds) and not any(z[1:]),'delivered vector')
        err = max(abs(z[0]/t-1) for t in bounds)
        worst = max(worst,err)
        counts[fmt]+=1
        records.append(dict(case=name,mode=fmt,fallback=flag,offset=pos,bytes=size,
                         scale_exponent=e,word0=frame[2:2+width][::-1].hex(),
                         relative_upper_ppb=math.ceil(10**9*err)))
        pos += size
        # Negative controls are mutations of a fresh frame, never the archive.
        try: decode(frame[2:],fmt)
        except ValueError as ex:
            require(str(ex)=='frame length','unexpected rejection')
            controls['omitted_scale_wrong_length']+=1
        else: raise ValueError('missing scale accepted')
        for label,wrong in [('ignored_scale',bytes(2)+frame[2:]),
                            ('scale_plus_one',struct.pack('<h',e+1)+frame[2:]),
                            ('copied_coordinate',frame[:2+width]+frame[2:2+width]+frame[2+2*width:])]:
            require(not safe(decode(wrong,fmt)[1],bounds),label)
            controls[label]+=1
    require(pos==len(data) and len(records)==30 and counts=={'FP32':14,'BF16':14,'FP64':2},'inventory')
    return dict(contract='optional_scaled_vector_v1',original_contract_recoveries=0,
                scope='independent offline coding experiment using precomputed reference targets',
                format='i16le shared exponent followed by 64 little-endian mode words',
                tolerance='1/10',reference_sha256=REFERENCE,stream_sha256=digest(data),
                passed=len(records),by_mode=dict(counts),raw_vector_bytes=pos-2*len(records),
                exponent_bytes=2*len(records),stream_bytes=pos,negative_controls=dict(controls),
                worst_relative_upper_ppb=math.ceil(10**9*worst),
                rows=records)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',type=Path,default=HERE.parent/'checks'/'reference.json')
    parser.add_argument('--out',type=Path,help='write to a fresh directory, otherwise verify the bundled files')
    args=parser.parse_args()
    source=args.reference.read_bytes()
    require(digest(source)==REFERENCE,'unexpected reference')
    obj=json.loads(source)
    trials=[(r,tuple(map(F,obj['oracle_intervals'][r['case']]))) for r in obj['rows'] if r['status']=='impossible']
    expected=make_frames(trials)
    folder=args.out or HERE
    packed,report=folder/'vectors.bin',folder/'receipt.json'
    if args.out:
        folder.mkdir(mode=0o700)
        packed.write_bytes(expected)
    actual=packed.read_bytes()
    require(actual==expected,'payload differs')
    result=audit(trials,actual)
    text=json.dumps(result,indent=2,sort_keys=True)+'\n'
    if args.out: report.write_text(text)
    require(text==report.read_text(),'receipt mismatch')
    print('PASS',result['passed'],'scaled vectors,',len(actual),'bytes, worst relative upper bound',
          result['worst_relative_upper_ppb'],'ppb. Zero additional original-format recoveries.')

if __name__=='__main__':main()
