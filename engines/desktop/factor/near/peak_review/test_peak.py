"""Independent compact width, mode and mutation controls."""
from pathlib import Path
from fractions import Fraction as Q
from unittest import TestCase,main
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import peak_ref as r,render as f,low_mark as lm
import controls
from raw_cases import low_marks,witness


def flip(p,j,b=0):
    v=bytearray(p)
    v[j]^=1<<b
    return bytes(v)


class Verify(TestCase):
    def test_01_high(self):
        self.assertLess(Q(511<<486,(1<<499)-511),Q(1,16))
        self.assertLess(Q(64<<231,(1<<250)-64),Q(1,1<<12))
        for j in range(1,17):
            self.assertEqual(r._cold.constants()[j-1]>>157,f.step(j))
            t=1<<499
            for i,z in enumerate(f.power(j)):
                if i:t=r._mul(t,f.step(j))>>499
                self.assertEqual(z,t)
                self.assertLess(z,1<<511)

    def test_02_signed_widths(self):
        for w in range(1,46):
            b=1<<(8*w-1)
            for x in (0,1,-1,b-2,b-1,-b,-b+1,b,-b-1):
                width=r._nbytes(x)
                word=x.to_bytes(width,'little',signed=True)
                self.assertEqual(int.from_bytes(word,'little',signed=True),x)
                if width>1:
                    with self.assertRaises(OverflowError):x.to_bytes(width-1,'little',signed=True)
                for j in (1,2,w//2,w):
                    self.assertEqual(r._nbytes(x>>(8*j)),max(1,width-j))

    def test_03_all_widths(self):
        flags=set()
        for n in range(1,33):
            for a in range(1,5):
                m=a*n
                u=(32-n)*a
                dense=(32-n)*((18*a+7)//8)
                sparse=2*((u+7)//8)
                for room in set((505-dense,505-min(dense,sparse))):
                    for quick in (False,True):
                        high=not quick and room>=14*m
                        F=354 if high else 99
                        for values in ((Q(13),Q(-14)),(Q(0),Q(-1,1<<344),Q(1,1<<180)),(Q(1,2),Q(1,1<<100),Q(-4))):
                            x=(values*m)[:m]
                            ws=[r._nbytes(y*(1<<F)//1)for y in x]
                            h,b,w,c,actual=r._mode(room,ws,quick)
                            found,v,blob=f.candidates(x,room,high)
                            self.assertEqual((h,b,w),(high,v,found))
                            self.assertEqual(len(blob),sum(actual)+int(b)*m)
                            if b:self.assertEqual(tuple(blob[:m]),actual)
                            flags.add((h,b))
        self.assertEqual(flags,{(x,y)for x in (True,False)for y in (True,False)})

    def test_04_legal_branches(self):
        for data in (lm.example(),controls.maximum(),controls.escapes(),low_marks.data(copies=1),witness.pair()[0]):
            for quick,cold,p in f.four(data):
                z=r.layout(data,p,f.rom(),quick,cold)
                self.assertEqual(len(z),32)
                for q,seq in z.items():
                    if len(seq)>1:self.assertEqual(seq[-1][0],f.forward.target(data,q))
                with self.assertRaises(ValueError):r.layout(data,p,f.rom(),quick,not cold)
                for i,b in ((0,7),(0,6),(1,0),(2,4),(2,0),(3,0),(7,0),(511,7),(512,0),(2396,0)):
                    with self.assertRaises(ValueError):r.layout(data,flip(p,i,b),f.rom(),quick,cold)

    def test_05_binding(self):
        data=witness.pair()[0]
        p=f.body(data,f.build(data)[0])+bytes(15360)
        self.assertTrue(p[0]&64 and p[0]&128 and p[2]&16)
        a=4-(p[2]&15).bit_count()
        n=p[0]&63
        _,start=r._s._ordinary(p,True,32-n,a,(18*a+7)//8)
        for i in range(start,start+n*a+4):
            with self.assertRaises(ValueError):r.layout(data,flip(p,i),f.rom())
        with self.assertRaises(ValueError):r.layout(witness.pair()[1],p,f.rom())
        with self.assertRaises(ValueError):r.layout(data,p,f.rom(),quick=True)
        for table in (f.forward.paired(),flip(f.rom(),65280),flip(f.rom(),69410)):
            with self.assertRaises(ValueError):r.layout(data,p,table)
        for bad in (p+b'\0',p[:-1],p[:512]):
            with self.assertRaises(ValueError):r.layout(data,bad,f.rom())
        for b in (0,1,None,'yes'):
            with self.assertRaises(ValueError):r.layout(data,p,f.rom(),quick=b)


if __name__=='__main__':main(verbosity=2)
