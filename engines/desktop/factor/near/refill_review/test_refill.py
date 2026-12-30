"""Independent width, integrity, signed-field and empty-address regressions."""
from pathlib import Path
from unittest import main,TestCase
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import refill_ref as r, forward as f, controls as c
import bounds


def flip(b,i,s=0):
    z=bytearray(b)
    z[i]^=1<<s
    return bytes(z)


class Verify(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom=f.rom()
        cls.data=c.maximum()
        cls.root,cls.packet=f.build(cls.data)

    def test_01_rom(self):
        self.assertEqual(r.parent_rom(self.rom),f.paired())
        self.assertEqual(r.constants(),tuple(f.constant(j)for j in range(1,17)))
        for b in (self.rom[:-1],self.rom+b'\0',f.paired(),f.reserve_rom('Reserve')):
            with self.assertRaises(ValueError):r.verify_rom(b)
        for p in [0,4096,65279,*range(65280,66608),66608,69409,69410,69470,69471,-1]:
            with self.assertRaises(ValueError):r.verify_rom(flip(self.rom,p,p%8))

    def test_02_all_steps(self):
        for j in range(1,17):
            a,b=r.B,0
            c,d=divmod(f.constant(j),r.B)
            self.assertEqual(a*r.B+b,f.weights(j)[0])
            for w in f.weights(j)[1:]:
                a,b=r._advance(a,b,c,d)
                self.assertEqual(a*r.B+b,w)
                self.assertLess(a,1<<340)
                self.assertLess(b,r.B)

    def test_03_signed_division(self):
        for d in (1,3,7,r.B-1,r.B+1,r.W+11,1<<678,(1<<679)-1):
            for n in (0,1,d-1,d,d+1,d*128,d*128-1,d//(1<<126)):
                for t in (n,-n):
                    self.assertEqual(r._ratio(t,d),(t<<624)//d)
        for n,d in ((0,0),(1,-1),(129,1),(-129,1),(0,1<<679)):
            with self.assertRaises(ValueError):r._ratio(n,d)
        with self.assertRaises(ArithmeticError):r._mul(1<<511,1)
        with self.assertRaises(ArithmeticError):r._limit(1<<1023)

    def test_04_geometry(self):
        self.assertEqual(bounds.bound()['wire_max'],1884)
        self.assertEqual(len(bounds.flip()),5)
        self.assertEqual(r.original(self.packet),self.root)
        rows,size=r.groups(self.packet)
        self.assertEqual(size,1884)
        self.assertEqual([z[0]for z in rows].count(16),85)
        self.assertEqual([z[0]for z in rows].count(4),172)
        _,p=f.build(c.escapes())
        self.assertEqual(sum(v[0]==255 for v in r.groups(p)[0]),8)
        # A count-only corruption on the first escape or its two bytes.
        for i in (512,512+117,512+122,512+123,512+124):
            with self.assertRaises(ValueError):r.layout(c.escapes(),flip(p,i),self.rom)
        # Every single byte in the entire used group block must affect
        # decoded signed groups or cause structural rejection.
        for i in range(512,2396):
            try:t=r.groups(flip(self.packet,i,i%8))[0]
            except ValueError:continue
            self.assertNotEqual(rows,t)

    def test_05_input_binding(self):
        for z in (self.packet[:-1],self.packet+b'\0',self.root):
            with self.assertRaises(ValueError):r.layout(self.data,z,self.rom)
        for i in (0,1,2,3,4,5,6,7,55,100,300,511,512,513,516,599,600,1023,
                  1024,1535,1536,2047,2048,2395,2396,2559,2560,-1):
            with self.assertRaises(ValueError):r.layout(self.data,flip(self.packet,i),self.rom)
        for z in (self.data[:-1],self.data+b'\0',bytes(20480),c.count(255),flip(self.data,6)):
            with self.assertRaises(ValueError):r.layout(z,self.packet,self.rom)
        p=f.build(bytes(20480))[1]
        self.assertEqual(r.groups(p),((),0))
        with self.assertRaises(ValueError):r.original(flip(p,512))

    def test_06_signed_endpoints(self):
        # Synthetic structural-only tests of the largest representable sums.
        for n in (1,2,3,4,127,128,254,255,256,1023,1024,2047,2048):
            first=(n,128*n,-128*n,0,-1)
            for bad in (False,True):
                out=bytearray(self.root[:512])
                fields=[first,(2048-n,0,0,0,0)]+[(0,0,0,0,0)]*255
                for i,(c0,*v) in enumerate(fields):
                    if c0>=255:out.extend([255,c0%256,c0//256])
                    else:out.append(c0)
                    if not c0:continue
                    if i==0 and bad:v[0]+=1
                    b=8+c0.bit_length()
                    y=sum((x%(1<<b))<<(b*j) for j,x in enumerate(v))
                    out.extend(y.to_bytes((b+1)//2,'little'))
                blob=bytes(out).ljust(15872,b'\0')
                if bad:
                    with self.assertRaises(ValueError):r.groups(blob)
                else:self.assertEqual(r.groups(blob)[0],tuple(fields))

    def test_07_empty_extremes(self):
        data=c.count(1024)
        root,p=f.build(data)
        rows,size=r.groups(p)
        self.assertFalse(rows[0][0] or rows[-1][0])
        entries=r.layout(data,p,self.rom)
        # Resetting to unity at the first occupied address is a different
        # approximation. Check the integer masses, not only the rounded words.
        for q in (-1,1):
            self.assertEqual(entries[q][-1][0],f.target(data,q))
            w=f.weights(1)
            v=rows if q>0 else rows[::-1]
            pos=next(i for i,r in enumerate(v)if r[0])
            self.assertNotEqual(sum(t[0]*h for t,h in zip(v,w)),
                                sum(t[0]*h for t,h in zip(v[pos:],w)))


if __name__=='__main__':main(verbosity=2)
