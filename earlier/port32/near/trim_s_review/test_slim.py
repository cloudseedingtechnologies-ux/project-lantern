"""Independent Trim32S layout, guard and rejection tests."""
import sys,struct
from pathlib import Path
from unittest import TestCase,main
from itertools import product

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import slim_ref as r
from examples import slim, paired, bits, ROM, raw, witness, low_marks, fixtures


def mutate(buf,i,bit):
    corrupt=bytearray(buf)
    corrupt[i]^=1<<bit
    return bytes(corrupt)


def base_case(a,n,count,flat):
    """Structural 18-bit codes and signed floor fields. Physical weights not implied."""
    s,w=fixtures.geometry(a,n)
    m=a*n
    mask=15^((1<<a)-1)
    v=[1 if j<count else (2+83*j)&131071 for j in range((32-n)*a)]
    sign=[bool(j%2) for j in range(len(v))]
    ordinary=bytes()
    for i in range(32-n):
        idx=i*a
        lane=[v[k]+(sign[k]<<17) for k in range(idx,idx+a)]
        ordinary+=bits(lane,18)
    packed=bits([z==1 for z in v],1)+bits(sign,1)+bits([z for z in v if z!=1],17)
    widths=([w]+[1]*(a-1))*n if flat else [w]*m
    def grow(size):
        return 0 if m==0 else max(0,min(15,(13 if w<=13 else 42)-w,(505-size-sum(widths)-m)//m))
    d0=grow(len(ordinary))
    d1=grow(len(packed))
    def record(mode):
        d=d1 if mode else d0
        l=packed if mode else ordinary
        msg=bytearray([n+128*mode,w,mask+16*d])+((1<<n)-1).to_bytes(4,'little')+l
        if d:msg.extend(widths)
        for j,b in enumerate(widths):
            x=1<<(8*b-2) if j%2==0 else -(1<<(8*b-1))
            z=(x<<(8*d))+(256**d-1 if j%3==0 else 0)
            msg.extend(z.to_bytes(b+d if d else w,'little',signed=True))
        if len(msg)>512:raise ArithmeticError("abstract geometry")
        return bytes(msg).ljust(15872,b'\0')
    return record(False),record(d1>d0),d0,d1


def select(options,start):
    for x in options[start:]:
        words,vote=r.vote(*x)
        if vote!='HOLD':break
    return words if vote=='YES' else (),vote


class TestSlim(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=witness.pair()
        cls.old,cls.msg=slim(cls.rows[0])
        cls.rom=paired()

    def test_01_every_structural_count(self):
        groups=set()
        gains=set()
        for a in range(5):
            for n in range(33 if a else 1):
                groups.add((a,n))
                for count in range((32-n)*a+1):
                    for flat in (True,False):
                        prior,msg,d0,d1=base_case(a,n,count,flat)
                        self.assertEqual(r.original(msg),prior)
                        self.assertEqual(msg!=prior,d1>d0)
                        gains.add(max(d0,d1))
        self.assertEqual(len(groups),133)
        self.assertIn(15,gains)
        self.assertIn(0,gains)

    def test_02_old_untouched(self):
        for i in (1,2):
            data=low_marks.data(copies=i)
            original,msg=slim(data)
            self.assertEqual(original,msg)
            self.assertEqual(r.layout(data,msg,ROM),r._trim.layout(data,original,ROM))
            prior,bad=slim(data,force=True)
            self.assertNotEqual(prior,bad)
            with self.assertRaises(ValueError):
                r.layout(data,bad,ROM)
        with self.assertRaises(ValueError):
            r.layout(self.rows[0],self.old,ROM)

    def test_03_two_roms(self):
        self.assertEqual(r.unpaired(self.rom),ROM)
        self.assertTrue(r.verify_rom(ROM))
        self.assertEqual(r.layout(self.rows[0],self.msg,ROM),
                         r.layout(self.rows[0],self.msg,self.rom))
        for data in (ROM,self.rom):
            for i in (0,1,4095,4096,4159,4160,8194,62950,65279,65280,69409,69410,69470,69471,-1):
                with self.assertRaises(ValueError):
                    r.verify_rom(mutate(data,i,i%8))

    def test_04_unused_bits(self):
        chosen=list(struct.iter_unpack("<5h",low_marks.data()))
        data=raw([(*v[:4],0) for v in chosen])
        prior,msg=slim(data)
        self.assertTrue(msg[0]&128)
        self.assertEqual(r.original(msg),prior)
        for i in (7+9,7+19):
            for b in (6,7):
                with self.assertRaises(ValueError):
                    r.original(mutate(msg,i,b))
        # This masked case uses every magnitude bit. Use the collision
        # fixture for a magnitude ending inside a byte.
        self.assertEqual((78-int.from_bytes(msg[7:17],"little").bit_count())*17%8,0)
        n=(120-int.from_bytes(self.msg[7:22],"little").bit_count())*17
        self.assertEqual(n,969)
        for bit in range(n%8,8):
            with self.assertRaises(ValueError):
                r.original(mutate(self.msg,37+n//8,bit))

    def test_05_inconsistent_magnitude(self):
        # Force an explicitly stored magnitude to 1. Even numerical equivalence
        # would be noncanonical under this bitmap.
        msg=bytearray(self.msg)
        offset=7+2*((120+7)//8)
        msg[offset]=1
        msg[offset+1]=0
        msg[offset+2]&=254
        with self.assertRaisesRegex(ValueError,"unmarked unit magnitude"):
            r.original(msg)
        for bit in (6,7):
            with self.assertRaises(ValueError):
                r.original(mutate(self.msg,0,bit))

    def test_06_masked_physical_growth(self):
        src=list(struct.iter_unpack('<5h',low_marks.data(copies=1)))
        for mask in range(16):
            data=raw([(k,*(0 if mask>>i&1 else x for i,x in enumerate(v))) for k,*v in src])
            old,p=slim(data)
            series=r.layout(data,p,self.rom)
            prior=r._trim.layout(data,old,ROM)
            self.assertEqual(r.original(p),old)
            for q,s in series.items():
                self.assertEqual(s[:len(prior[q])],prior[q])
                self.assertEqual(select(s,0),select(s,r.guard(s)))

    def test_07_half_integer_guard(self):
        for f in (19,83,99,106,226,314):
            u=1<<f
            for low in range(-16,16):
                tie=(low*2+1)<<(f-1)
                for delta in (-1,0,1):
                    x=tie+delta
                    for tail in (0,1,255):
                        boxes=[((x,10*u,0,0),f,2,12),
                               ((x*256+tail,2560*u,0,0),f+8,2,12)]
                        self.assertEqual(r.guard(boxes),int(delta!=0))
                        votes=[r.vote(*v) for v in boxes]
                        self.assertEqual([s for w,s in votes],['YES','YES'])
                        self.assertEqual(select(boxes,0),select(boxes,r.guard(boxes)))
                        self.assertEqual(votes[0]!=votes[1],delta==0 and low%2==0 and tail>0)
        # Canonical positive zero despite a negative coordinate at a midpoint.
        self.assertEqual(r.vote((-(1<<18),10<<19,0,0),19,2,12)[0][0],0)

    def test_08_inclusive_threshold_cell(self):
        for f in (19,83,99,106,226,314):
            u=1<<f
            for pivot in (0,u//2,10*u//11,10*u//9,11*u//2):
                for step,sign,tail in product(range(-6,7),(-1,1),(0,1,127,255)):
                    x=sign*(pivot+step)
                    series=[((x,0,0,0),f,2,14),((256*x+tail,0,0,0),f+8,2,14)]
                    self.assertEqual(select(series,0),select(series,r.guard(series)))
        u=1<<19
        self.assertEqual(r.vote((11*u,0,0,0),19,u,14)[1],'YES')
        self.assertEqual(r.vote((11*u,0,0,0),19,u+1,14)[1],'HOLD')

    def test_09_all_bits_of_first_record(self):
        for i in range(512):
            for bit in range(8):
                with self.assertRaises(ValueError,msg=(i,bit)):
                    r.layout(self.rows[0],mutate(self.msg,i,bit),ROM)
        for i in (512,1023,-1):
            with self.assertRaises(ValueError):
                r.layout(self.rows[0],mutate(self.msg,i,0),ROM)
        with self.assertRaises(ValueError):
            r.layout(self.rows[1],self.msg,ROM)

    def test_10_signed_witness(self):
        for sign in (-1,1):
            for data,answer in zip(self.rows,('YES','IMPOSSIBLE'),strict=True):
                rows=list(struct.iter_unpack('<5h',data))
                alt=raw([(-k,*[sign*x for x in v[::-1]]) for k,*v in rows[::-1]])
                old,s=slim(alt)
                b=r.layout(alt,s,ROM)[-1]
                self.assertEqual(r.original(s),old)
                self.assertEqual(select(b,0),select(b,r.guard(b)))
                self.assertEqual(select(b,0)[1],answer)


if __name__=='__main__':main(verbosity=2)
