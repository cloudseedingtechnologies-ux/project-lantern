"""Independent negative controls for the optional final refinements."""
from pathlib import Path
from unittest import TestCase,main
import sys,json,struct
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import reserve_ref as ref
from raw_cases import witness,rom,serialize,constant,slim,end_of,raw
from shapes import rows
from seek_residual import control


def flip(data,j,bit):
    a=bytearray(data)
    a[j]^=1<<bit
    return bytes(a)


class CheckReserve(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x,cls.other=witness.pair()
        cls.base=slim(cls.x)[1]

    def test_01_weights_and_products(self):
        # Unbounded direct arithmetic in the tests only.
        S=1<<560
        self.assertEqual(ref.constants(),tuple(constant(i)for i in range(1,17)))
        for q,c in enumerate(ref.constants(),1):
            wt=expected=S
            for t in range(257):
                self.assertEqual(wt,expected)
                self.assertLess(wt,1<<572)
                for signed in (-262144,-129,-1,0,1,129,262144):
                    self.assertEqual(ref._times(wt,signed),wt*signed)
                if t<256:
                    wt=ref._one(wt,c)
                    expected=(expected*c)>>560
        for a in (0,1,2**280-1,2**280,2**560,2**572-1):
            for b in (0,1,2**280-1,2**280,2**560,2**561-1):
                self.assertEqual(ref._one(a,b),a*b>>560)
        with self.assertRaises(ArithmeticError):
            ref._one(1<<792,1<<560)

    def test_02_rom_errors(self):
        a,b=rom('Extra338'),rom('Reserve')
        for k,data in [('Extra338',a),('Reserve',b)]:
            self.assertEqual(ref.parent_rom(data,k),a)
            for j in (0,4095,4096,65279,65280,66415,66416,69409,69410,69470,69471,-1):
                with self.assertRaises(ValueError):
                    ref.verify_rom(flip(data,j,0),k)
            for bad in (data[:-1],data+b'\0',ref._s.unpaired(a)):
                with self.assertRaises(ValueError):
                    ref.verify_rom(bad,k)
        for j in range(16):
            for i in (0,35,70):
                with self.assertRaises(ValueError):
                    ref.verify_rom(flip(b,65280+71*j+i,j%8),'Reserve')
        for k,bad in [('Extra338',b),('Reserve',a),('Other',a)]:
            with self.assertRaises(ValueError):
                ref.verify_rom(bad,k)

    def test_03_permitted_surface(self):
        for p,ok in ((19,True),(21,False),(40,False)):
            data=rows((p,))
            prior=slim(data)[1]
            for k in ('Reserve','Extra338'):
                z=serialize(data,prior,k)
                enabled=(k=='Reserve')or ok
                self.assertEqual(z!=prior, enabled)
                self.assertEqual(ref.original(z,k),prior)
                with self.assertRaises(ValueError):
                    ref.layout(data,flip(z,0,6),rom(k),k)
        # A complete F330 prefix with no remaining room.
        data=rows((0,0,23,41))
        prior=slim(data)[1]
        self.assertEqual(end_of(prior),512)
        for k in ('Reserve','Extra338'):
            self.assertEqual(ref.original(prior,k),prior)
            with self.assertRaises(ValueError):
                ref.original(flip(prior,0,6),k)

    def test_04_signed_tails(self):
        for sign,expect in ((1,-6444215867117727),(-1,302231461347873160794270)):
            data=control(34,[sign*i for i in (38,38,57,-11,-25,-25)])
            p=slim(data)[1]
            blob=serialize(data,p,'Reserve')
            b=ref.layout(data,blob,rom('Reserve'),'Reserve')[1]
            self.assertEqual([v[1]for v in b],[330,408])
            z=b[-1][0][1]-(b[-2][0][1]<<78)
            self.assertEqual(z,expect)
            self.assertEqual(int.from_bytes(blob[end_of(p)+30:end_of(p)+40],"little",signed=True),expect)
            # Under the proposed 80-bit signed format, omitting both guard bits
            # by retaining only the low 78 would silently change both numbers.
            self.assertNotEqual(z,z%(1<<78))
            bad=bytearray(blob)
            bad[end_of(p)+39]&=63
            with self.assertRaises(ValueError):
                ref.layout(data,bad,rom('Reserve'),'Reserve')

    def test_05_mutations(self):
        pos=end_of(self.base)
        self.assertEqual(pos,407)
        for k,width in [('Extra338',1),('Reserve',10)]:
            z=serialize(self.x,self.base,k)
            self.assertNotEqual(z,self.base)
            self.assertEqual(ref.original(z,k),self.base)
            bads=[z[:-1],z+b'\0',self.base]
            for bad in bads:
                with self.assertRaises(ValueError):
                    ref.layout(self.x,bad,rom(k),k)
            with self.assertRaises(ValueError):
                ref.layout(self.other,z,rom(k),k)
            for i in [0,1,2,3,4,5,6,7,25,30,91,pos-1,pos+8*width,511,512,-1]:
                with self.assertRaises(ValueError):
                    ref.layout(self.x,flip(z,i,i%8),rom(k),k)
            for i in range(pos,pos+8*width):
                for bit in range(8):
                    with self.assertRaises(ValueError):
                        ref.layout(self.x,flip(z,i,bit),rom(k),k)

    def test_06_unchanged_all_zero(self):
        p=bytes((0,0,15)).ljust(15872,b'\0')
        for k in ('Extra338','Reserve'):
            d=ref.layout(bytes(20480),p,rom(k),k)
            self.assertEqual(len(d),32)
            for b in d.values():
                self.assertEqual(len(b),1)
                self.assertEqual(ref.vote(*b[0]),((0,0,0,0),'YES'))


if __name__=='__main__':main(verbosity=2)
