"""Offline trim checker tests. Standard-library Python 3.11+ with -IBS."""
from pathlib import Path
from fractions import Fraction
from unittest import TestCase, main
from itertools import product
import sys, struct

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trim_ref as r
import fixtures
from fixtures import put, build, ROM, QUERIES, raw
import witness
import low_marks


def corrupt(blob, i, bit=0):
    v=bytearray(blob)
    v[i]^=1<<bit
    return bytes(v)


def abstract(n, a, values):
    """Synthetic serialized layout. No claim about physical realizability."""
    j,w=fixtures.geometry(a,n)
    split=7+j*(32-n)
    m=a*n
    mask=(16-(1<<a)) if a else 15
    flags=(1<<n)-1
    sizes=[fixtures.narrow(v) for v in values]
    hs=42 if w>=14 else 13
    d=max(0,min(hs-w,15,(512-split-sum(sizes)-m)//m)) if m else 0
    msg=bytearray([n,w,mask])+flags.to_bytes(4,"little")+bytes(split-7)
    basic=bytes(msg)+b"".join(put(v,w) for v in values)
    if d:
        msg[2]+=16*d
        msg.extend(sizes)
        for x,b in zip(values,sizes,strict=True):
            # Nonzero low tails include the extrema.
            u=x*256**d+(256**d-1 if x&1 else 0)
            msg.extend(put(u,b+d))
    else:
        msg=bytearray(basic)
    return bytes(msg).ljust(15872,b"\0"),basic.ljust(15872,b"\0"),d,len(msg)


class TestTrim(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=witness.pair()
        cls.cases=[build(v) for v in cls.rows]

    def test_01_collision(self):
        report=witness.main()
        self.assertEqual([v['margin_256'] for v in report],[[829775351,829775352],[-846445666,-846445665]])
        self.assertTrue(all(v["old_F"]==226 and v["new_F"]==314 and v["d"]==11 and
                            v["used"]==509 and v["marked"]==[-1,1] for v in report))
        for i,(old,packet) in enumerate(self.cases):
            # The other raw input agrees on all old fields.
            self.assertEqual(r._port.layout(self.rows[i],old,ROM),r._port.layout(self.rows[1-i],old,ROM))
            with self.assertRaises(ValueError):
                r.layout(self.rows[1-i],packet,ROM)
            # A perfectly valid Port or smaller Trim is noncanonical under this contract.
            with self.assertRaises(ValueError):
                r.layout(self.rows[i],old,ROM)
            with self.assertRaises(ValueError):
                r.layout(self.rows[i],build(self.rows[i],force=10)[1],ROM)

    def test_02_all_layouts(self):
        geometries=set()
        growth=set()
        for a in range(5):
            for n in range(33 if a else 1):
                geometries.add((a,n))
                j,w=fixtures.geometry(a,n)
                m=a*n
                for i in range(1,max(w,1)+1):
                    hi=1<<(8*i-1)
                    values=[[-hi,hi-1][b%2] for b in range(m)]
                    for pattern in (values, [v if k%a==0 else 0 for k,v in enumerate(values)]):
                        msg,original,d,used=abstract(n,a,pattern)
                        growth.add(d)
                        self.assertLessEqual(used,512)
                        self.assertEqual(r.original(msg),original)
                        self.assertLessEqual(w+d,42 if w>=14 else 13)
                        if d:
                            bad=bytearray(msg)
                            bad[7+j*(32-n)]=w+1
                            with self.assertRaises(ValueError):
                                r.original(bad)
        self.assertEqual(len(geometries),133)
        self.assertEqual(growth,set(range(16)))

    def test_03_extremes(self):
        for b in range(1,43):
            lim=1<<(8*b-1)
            for x in (-lim,-lim+1,-129,-128,-127,-1,0,1,127,128,lim-1):
                if not -lim<=x<lim:
                    continue
                s=put(x,b)
                self.assertEqual(r._minimal(s),fixtures.narrow(x))
                for d in range(16):
                    for n in (0,1,256**d//2,256**d-1) if d else (0,):
                        t=put(x*256**d+n,b+d)
                        self.assertEqual(t[d:],s)
                        self.assertEqual(r._signed(t[d:]),x)

    def test_04_remainder_bounds(self):
        # Construct exact negative and positive floor neighbors at all precisions.
        for w in range(3,43):
            high=w>=14
            f=8*w-(6 if high else 5)
            for d in range(1+min(15,(42 if high else 13)-w)):
                offset=126+f
                mass=(1<<(502 if high else 266))-1
                for x in (-17,-16,-1,0,1,16,17):
                    base=x*mass//(1<<126)
                    for signed in (base-1,base,base+1):
                        whole=(signed<<offset)//mass
                        rem=r._tail(whole,signed,mass,f,d)
                        self.assertEqual(rem+(whole<<(8*d)),(signed<<(offset+8*d))//mass)
                        self.assertLess(rem,256**d)
                        self.assertGreaterEqual(rem,0)
                        with self.assertRaises(ValueError):
                            r._tail(whole+1,signed,mass,f,d)

    def test_05_q250_growth_and_no_growth(self):
        for i in range(1,5):
            data=low_marks.data(copies=i)
            old,packet=build(data)
            self.assertEqual(packet[:3],bytes((6,11,32 if i<3 else 0)))
            self.assertEqual(r.original(packet),old)
            self.assertEqual(old==packet,i>=3)
            got=r.layout(data,packet,ROM)
            self.assertEqual([q for q,x in got.items() if x[0][1]!=3],[-8,-7,-6,6,7,8])
            self.assertEqual([x[1] for x in got[8]],[83,99] if i<3 else [83])

    def test_06_zero_ordinary_and_masks(self):
        sample=list(struct.iter_unpack("<5h",self.rows[0]))
        for mask in range(16):
            data=raw([(k,*(0 if mask>>i&1 else x for i,x in enumerate(v))) for k,*v in sample])
            old,packet=build(data)
            boxes=r.layout(data,packet,ROM)
            self.assertEqual(tuple(boxes),QUERIES)
            self.assertEqual(packet[2]&15,mask)
            self.assertEqual({q:b[0] for q,b in boxes.items()},r._port.layout(data,old,ROM))
            for group in boxes.values():
                for centers,f,rad,m in group:
                    self.assertTrue(all(not x for i,x in enumerate(centers) if mask>>i&1))
                    self.assertEqual(m,mask)
                    if mask==15:
                        self.assertEqual(r.vote(centers,f,rad,m),((0,0,0,0),"YES"))
        for rows in (fixtures.random_rows(),[(-128,128,0,-128,0)]*2048):
            data=raw(rows)
            old,packet=build(data)
            self.assertEqual(old,packet)
            self.assertTrue(all(len(v)==1 for v in r.layout(data,packet,ROM).values()))

    def test_07_noncanonical_sizes(self):
        old,p=self.cases[0]
        # Sign-extend the second field without changing its integer value.
        b=bytearray(p)
        b[278]+=1
        insert=285+29+11+19+11
        b.insert(insert,255 if p[insert-1]&128 else 0)
        b.pop()
        with self.assertRaisesRegex(ValueError,"unnecessary sign bytes"):
            r.original(b)
        # Zero and over-wide lengths, bad flags, impossible versions.
        for where,byte in ((277,0),(277,30),(0,1),(1,28),(2,0xf0),(3,1)):
            b=bytearray(p);b[where]=byte
            with self.assertRaises(ValueError):
                r.layout(self.rows[0],b,ROM)

    def test_08_every_record_byte(self):
        p=self.cases[0][1]
        for i in (*range(512),512,1023,-1):
            with self.assertRaises(ValueError,msg=str(i)):
                r.layout(self.rows[0],corrupt(p,i,i%8),ROM)
        for item in (p[:-1],p+b"\x00",p[:512]):
            with self.assertRaises(ValueError):
                r.layout(self.rows[0],item,ROM)

    def test_09_rejected_inputs(self):
        data=self.rows[0]
        packet=self.cases[0][1]
        for invalid in (data[:-1],data+b"\x00",b"\x81\x00"+data[2:],data[:-2]+b"\x7f\xff"):
            with self.assertRaises(ValueError):
                r.layout(invalid,packet,ROM)
        for i in (0,8193,8194,69409,69410,69470,69471,-1):
            with self.assertRaises(ValueError):
                r.layout(data,packet,corrupt(ROM,i),)
        self.assertTrue(r.verify_rom(ROM))

    def test_10_signs_and_permutation(self):
        for sign in (1,-1):
            rows=list(struct.iter_unpack("<5h",self.rows[1]))
            rows=[(-k,*(sign*x for x in vals[::-1])) for k,*vals in rows]
            source=raw(rows)
            a,b=build(source)
            first,last=r.layout(source,b,ROM)[-1]
            self.assertEqual(r.vote(*first)[1],"HOLD")
            self.assertEqual(r.vote(*last)[1],"IMPOSSIBLE")
            self.assertEqual(r.original(b),a)
            self.assertEqual(build(raw(rows[::-1])),(a,b))


if __name__=="__main__":main(verbosity=2)
