"""Port32 tests from physical rows and direct rational fixtures, without a producer."""

from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path
import os
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"lens_audit")]
import port_ref as ref
import nearest_pair
from fixture import (ROM, INC, BASE_ROM, QUERIES, values_for, big,
                     raw, random_rows, difference, old_witness, mutate)
from lens_edge import FACTORS, witness as lens_witness
from test_verify import bf_value


def geometry(a,n):
    j = (0,3,5,7,9)[a]
    width = max([0]+[w for w in range(1,43)
                     if n and 7+(32-n)*j+a*n*w<=512])
    return j,width


def encode(v):
    """Independent forward map from a Fraction in least BF16 units."""
    u = 8*abs(v)
    h = max(0,int(u).bit_length()-10)
    mant = int(u) >> h
    if u != mant << h:
        mant |= 1
    return (int(v<0)<<17) + (h<<10) + mant


def fixture(rows):
    """Direct, row-wise reference serialization. Used only for synthetic tests."""
    keys, *cols = zip(*rows,strict=True)
    mask = sum(1<<i for i,col in enumerate(cols) if all(
        sum(val for key,val in zip(keys,col) if key==k)==0 for k in set(keys)))
    live = [col for i,col in enumerate(cols) if not mask & (1<<i)]
    ordinary,marks = [],[]
    flags = 0
    for i,q in enumerate(QUERIES):
        values = values_for(keys,live,q,False)
        if F(1,4) <= max(map(abs,values),default=0) < 16:
            marks.append((q,values))
            flags += 2**i
        else:
            ordinary.append(values)
    n = len(marks)
    j,w = geometry(len(live),n)
    msg = bytearray([n,w,mask]) + flags.to_bytes(4,"little")
    for values in ordinary:
        packed = sum(encode(v) << (18*i) for i,v in enumerate(values))
        msg += packed.to_bytes(j,"little")
    for q,values in marks:
        if w>=14:
            values = values_for(keys,live,q,True)
        msg += big(values,w)
    return bytes(msg).ljust(15872,b"\0")


def polynomial_rows(n):
    """Physical inputs with four (n=30) or five (n=35) marked queries."""
    p = [1]
    for f in FACTORS[:n]:
        p = [x-y for x,y in zip([0]*f+p,p+[0]*f)]
    if n==35:
        p = [4*x-2*y for x,y in zip(p+[0]*24,[0]*24+p)]
    empty = [0]*256
    shift = 128-len(p)//2
    empty[shift:shift+len(p)] = p
    rows = []
    for k,total in enumerate(empty,-128):
        v,r = divmod(total,8)
        for i in range(8):
            t = v+(i<r)
            rows.append((k,t,-t,t,-t))
    return rows


class TestPort(unittest.TestCase):
    def test_01_rom_and_invalid_inputs(self):
        self.assertTrue(ref.verify_rom(ROM))
        for i in (0,8193,8194,69409,69410,69470,69471,-1):
            with self.assertRaises(ValueError):
                ref.verify_rom(mutate(ROM,i))
        for bad in (BASE_ROM,ROM[:-1],ROM+b"\0"):
            with self.assertRaises(ValueError):
                ref.verify_rom(bad)
        zeros = bytes(20480)
        buf = bytes([0,0,15]).ljust(15872,b"\0")
        for data in (zeros[:-1],zeros+b"\0",b"\x81\0"+zeros[2:],zeros[:-2]+b"\x7f\xff"):
            with self.assertRaises(ValueError):
                ref.layout(data,buf,ROM)
        for bad in (buf[:512],buf[:-1],buf+b"\0",mutate(buf,7),mutate(buf,-1)):
            with self.assertRaises(ValueError):
                ref.layout(zeros,bad,ROM)

    def test_02_all_133_geometries(self):
        for a in range(5):
            for n in range(33 if a else 1):
                j,w = ref._geometry(a,n)
                self.assertEqual((j,w),geometry(a,n))
                self.assertLessEqual(7+(32-n)*j+n*a*w,512)
                if n:
                    self.assertTrue(3<=w<=42)
                    f = 8*w-5 if w<=13 else 8*w-6
                    eps = F(2)**(f-110) if w<=13 else 8448*F(2)**(f-346)
                    self.assertLessEqual(eps,F(33,256))
                    A = 2*(3+eps)
                    bound = F(11,10)*A / (F(10,11)*2**f-A)
                    self.assertLess(bound,F(1385,10**8))
        self.assertEqual([ref._geometry(4,n)[1] for n in range(6)],[0,42,29,20,15,13])
        with self.assertRaises(ValueError):
            ref._geometry(0,1)
        for edge,lower,equal,upper in ((1,False,True,True),(64,True,False,False)):
            for delta,want in zip((-1,0,1),(lower,equal,upper)):
                self.assertEqual(ref._is_marked(1<<136,(0,-256*edge-delta,0,0)),want)

    def test_03_every_ordinary_bf16_midpoint(self):
        # All adjacent pairs between zero and one, both signs, plus neighbors
        # only 2^-80 least units to each side. Endpoints may change binade.
        for b in range(0x3F80):
            midpoint = (bf_value(b)+bf_value(b+1)) << 79
            for delta,positive in ((-1,b),(0,b+(b&1)),(1,b+1)):
                for sign in (-1,1):
                    num = sign*(midpoint+delta)
                    code = encode(F(num,1<<80))
                    c,h = ref._decode_field(code,1<<206,num)
                    word = positive | (0x8000 if positive and sign<0 else 0)
                    self.assertEqual(ref._scalar._nearest(c,3),(word,bf_value(word)<<3))
                    self.assertEqual((c<<80)==8*num, delta==0)
                    self.assertLess(abs((c<<80)-8*num),1<<(h+80))

    def test_04_normalized_fields_and_rejections(self):
        # All possible (h,m) pairs through the physical upper endpoint.
        seen = 0
        for h in range(128):
            for m in range(512 if h else 0,513 if h==127 else 1024):
                code = (h<<10)+m
                v = m<<h
                self.assertEqual(ref._decode_field(code,1<<129,v),(v,h))
                seen += 1
                if h==127:
                    continue
                for d in (1,3):
                    num = ((4*m+d)<<h)
                    self.assertEqual(ref._decode_field(code|1,1<<131,num),((m|1)<<h,h))
        self.assertEqual(seen,65537)
        for code,mass,v in ((1,1,0),(1<<17,1,0),(511+(1<<10),1<<129,1022),
                            (512,1<<129,1024),(2,1<<130,5),(1,1<<129,2),
                            (3,1<<129,2),(0,1<<130,1)):
            with self.assertRaises(ValueError):
                ref._decode_field(code,mass,v)

    def test_05_marked_signed_floors(self):
        for w in range(3,43):
            f = 8*w-(5 if w<=13 else 6)
            base = 1<<370
            near = 16*base + (1 if w>=14 else -1)
            nums = (-near,near,-1,0)
            buf = big([F(v,base) for v in nums],w)
            box = ref._marked(buf,w,base<<126,nums,range(4),0)
            expected = (-(16<<f)-(w>=14),(16<<f)-(w<=13),-1,0)
            self.assertEqual(box,(expected,f,2,0))
            with self.assertRaises(ValueError):
                ref._marked(mutate(buf,0),w,base<<126,nums,range(4),0)

    def test_06_all_masks_flags_and_padding(self):
        base = difference(13,4,252)
        for mask in range(16):
            rows = [(key,*[0 if mask&(1<<i) else (-1)**i*v for i in range(4)])
                    for key,v,*rest in base]
            data = raw(rows)
            buf = fixture(rows)
            boxes = ref.layout(data,buf,ROM)
            self.assertEqual(tuple(boxes),QUERIES)
            self.assertEqual(buf[2],mask)
            self.assertEqual(buf[0],2 if mask!=15 else 0)
            self.assertEqual(int.from_bytes(buf[3:7],"little"),3<<15 if mask!=15 else 0)
            for box in boxes.values():
                self.assertTrue(all(not box[0][i] for i in range(4) if mask&(1<<i)))
                self.assertEqual(box[3],mask)
                if mask==15:
                    self.assertEqual(ref.vote(*box),((0,0,0,0),"YES"))
            a = 4-mask.bit_count()
            if 0<a<4:
                j,w = geometry(a,2)
                corrupted = bytearray(buf)
                corrupted[6+j] |= 0x80
                with self.assertRaises(ValueError):
                    ref.layout(data,corrupted,ROM)
            if not mask:
                self.assertEqual(buf[1],29)
                for i in (0,1,2,3,4,5,6,7,8,15,16,276,277,305,392,393,508,509,511,512,-1):
                    with self.assertRaises(ValueError):
                        ref.layout(data,mutate(buf,i),ROM)

    def test_07_real_marked_branches_and_decimal_containment(self):
        for n,marked,w,frac in ((30,[-9,-8,8,9],15,114),(35,[-13,-12,13,14,15],13,99)):
            rows = polynomial_rows(n)
            buf = fixture(rows)
            boxes = ref.layout(raw(rows),buf,ROM)
            self.assertEqual(buf[:3],bytes([len(marked),w,0]))
            self.assertEqual([q for q,b in boxes.items() if b[1]==frac],marked)
            grouped = [sum(r[1] for r in rows[i:i+8]) for i in range(0,len(rows),8)]
            with localcontext() as ctx:
                ctx.prec = 210
                for q,box in boxes.items():
                    c,f,r,mask = box
                    weights = [(Decimal(q*k)/512).exp() for k in range(-128,128)]
                    val = sum(v*w for v,w in zip(grouped,weights)) * (1<<126)/(8*sum(weights))
                    self.assertLess(abs(val*(1<<f)-c[0]),r)
                    self.assertEqual(c,(c[0],-c[0]-(f!=3),c[0],-c[0]-(f!=3)))
                    words,outcome = ref.vote(*box)
                    if q not in marked:
                        self.assertEqual(outcome,"IMPOSSIBLE" if abs(val)<F(1,4) else "YES")
                    if outcome=="YES":
                        self.assertLessEqual(100*(val-bf_value(words[0]))**2,val*val)

    def test_08_legacy_pairs_resolve(self):
        for make,width,frac in ((old_witness,42,330),(lens_witness,29,226)):
            for case,status in enumerate(("IMPOSSIBLE","YES")):
                rows = make(case)
                buf = fixture(rows)
                self.assertEqual(buf[:2],bytes([2,width]))
                boxes = ref.layout(raw(rows),buf,ROM)
                self.assertEqual(boxes[1][1],frac)
                self.assertEqual(ref.vote(*boxes[1])[1],status)
                self.assertTrue(all(ref.vote(*v)[1]=="YES" for q,v in boxes.items() if q!=1))

    def test_09_extremes_zeros_and_true_ties(self):
        rows = [(-128,128,-128,0,128)]*2048
        boxes = ref.layout(raw(rows),fixture(rows),ROM)
        self.assertTrue(all(x==((1<<136,-(1<<136),0,1<<136),3,2<<127,4) for x in boxes.values()))
        rows = random_rows()
        self.assertTrue(all(ref.vote(*box)[1]=="YES"
                            for box in ref.layout(raw(rows),fixture(rows),ROM).values()))
        # All occupied-key means equal BF16 midpoints. Include both parities.
        ties = [(k,32+(j==0),32+(j<3),-32-(j==0),-32-(j<3))
                for k in range(-128,128) for j in range(8)]
        boxes = ref.layout(raw(ties),fixture(ties),ROM)
        self.assertTrue(all(ref.vote(*box)==((0x3e80,0x3e82,0xbe80,0xbe82),"YES")
                            for box in boxes.values()))

    def test_10_identical_packet_nearest_pair(self):
        self.assertEqual(nearest_pair.certify(0),nearest_pair.certify(1))
        for case in (0,1):
            self.assertEqual(fixture(nearest_pair.stream(case)),nearest_pair.packet())

    def test_11_bounds_and_inclusive_gate(self):
        self.assertLess(F(12,124),F(1,10))
        self.assertLess(F(4+2+4,512-4),F(1,10))
        self.assertEqual(1/(F(1,10)-F(1,256)),F(1280,123))
        self.assertLess(F(11,10)*F(1280,123),12)
        self.assertLess(12,F(9,10)*2**115)
        f = 19
        u = 1<<f
        # A synthetic nonphysical box [10,12] has proposal 11. The lower
        # corner attains exact equality. Moving it out one unit must fail.
        self.assertEqual(ref.vote((11*u,0,0,0),f,u,14),((11,0,0,0),"YES"))
        self.assertEqual(ref.vote((11*u,0,0,0),f,u+1,14)[1],"HOLD")
        for delta,want in ((-4,"IMPOSSIBLE"),(0,"HOLD"),(4,"YES")):
            self.assertEqual(ref.vote((10*u//11+delta,0,0,0),f,2,14)[1],want)

    def test_12_big_integer_extremes(self):
        for sign in (1,-1):
            grp = {-128*sign:(1,1,0,0,0),128*sign:(2047,2047*128,0,0,0)}
            d,v = ref._lens._high_moments(sign*16,grp,INC)
            self.assertEqual((d.bit_length(),v[0].bit_length(),(v[0]<<456).bit_length()),
                             (503,510,966))
        with self.assertRaises(ArithmeticError):
            ref._lens._mul(1<<511,1)
        with self.assertRaises(ArithmeticError):
            ref._lens._limited(1<<1023)


if __name__ == "__main__":
    print("Python",sys.version.split()[0],sys.platform,
          "affinity",sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
          "nice",os.nice(0) if hasattr(os,"nice") else None,flush=True)
    unittest.main(verbosity=2)
