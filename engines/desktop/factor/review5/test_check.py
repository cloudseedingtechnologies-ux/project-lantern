"""Synthetic checks for the standalone Zero102 audit. No staged files needed."""
import struct
import unittest

import check as c

class AuditTests(unittest.TestCase):
    def test_every_adjacent_bf16_midpoint_through_one(self):
        # Check both signs on either side and at every exact halfway point.
        for w in range(0x3f80):
            midpoint = (c.LATTICE[w] + c.LATTICE[w+1]) // 2
            for sign, bit in [(1, 0), (-1, 0x8000)]:
                for offset, expected in [(-1,w),(0,w+(w&1)),(1,w+1)]:
                    rounded, tie = c.round_endpoint(sign*(midpoint+offset))
                    self.assertEqual((rounded,tie), (bit | expected, offset==0))
        self.assertEqual(c.round_endpoint(0), (0,False))
        self.assertEqual(c.round_endpoint(-1), (0x8000,False))
        self.assertEqual(c.units(1), 1)
        self.assertEqual(c.units(0x3f80), 1 << 133)

    def test_no_ambiguous_rounding(self):
        half = 1 << (c.F-1)
        with self.assertRaisesRegex(ValueError,'unresolved'):
            c.nearest([(half-1, half+1)])

    def test_zero_and_ties_from_grouped_raw(self):
        # Two different key counts. Each pair has identical channel means.
        raw = b''.join(struct.pack('<5h', k, a, -a, s, 128)
                       for k, n in [(-4, 19), (7, 1005)]
                       for _ in range(n) for a,s in [(64,1),(65,-1)])
        g, const = c.group(raw)
        for q in (-16,-1,1,16):
            bounds = c.intervals(g,const,q)
            words, ties = c.nearest(bounds)
            self.assertEqual((words,ties), ([0x3f01,0xbf01,0,0x3f80],0))
            self.assertEqual(c.decision(bounds,words)[0],c.YES)
        raw = b''.join(struct.pack('<5h', k, a, -a, s, 128)
                       for k, n in [(-4, 19), (7, 493)]
                       for _ in range(n) for a,s in [(64,1),(64,-1),(64,1),(65,-1)])
        g, const = c.group(raw)
        self.assertEqual(c.nearest(c.intervals(g,const,1)), ([0x3f00,0xbf00,0,0x3f80],2))

    def test_inclusive_norm(self):
        z = [(0,0)]*3
        for offset, expected in [(0,c.YES),(1,c.NO)]:
            x = (10<<c.F) + offset
            self.assertEqual(c.decision([(x,x)]+z,[9,0,0,0])[0], expected)
        self.assertEqual(c.decision(z+[(0,0)],[0]*4), (c.YES,None))

    def test_corrupt_ledger(self):
        expected = [32768,0,0,0]
        r = dict(result=c.YES, feasible='POSSIBLE', nearest=c.fmt(expected), words=c.fmt(expected),
                 nonnearest='0', zero_sign='0', word_proof='1')
        c.check_answer(r,expected,c.YES)
        for edit, failure in [(dict(words='0000 0000 0000 0000'),'bitwise'),
                              (dict(nearest='0001 0000 0000 0000'),'numeric'),
                              (dict(result=c.NO),'feasibility'),
                              (dict(word_proof='0'),'reported')]:
            with self.assertRaisesRegex(ValueError,failure):
                c.check_answer(dict(r,**edit),expected,c.YES)

    def test_corrupt_trace(self):
        x = dict(action='ordinary', fraction=102, radius=2, centers=[0]*4,
                 verdict=c.YES, mask=15, words=[0]*4, proof=0)
        packet = bytes([15])+bytes(255)
        def inspect(t, p):
            c.check_trace(t,p,[(0,0)]*4,-1,[0]*4,c.YES,['zero']*4)
        inspect(x,packet)
        with self.assertRaisesRegex(ValueError,'scalar'):
            inspect(dict(x,proof=1),packet)
        corrupt = bytes([15,0,3])+bytes(253)
        with self.assertRaisesRegex(ValueError,'radius violation'):
            inspect(dict(x,centers=[3,0,0,0],proof=3),corrupt)
        with self.assertRaisesRegex(ValueError,'proof hash'):
            c.check_event({'proof':c.sha(b'nominal')},b'altered',None,None,None,None,None)

    def test_domain_failures(self):
        with self.assertRaisesRegex(ValueError, 'truncated'):
            c.group(bytes(c.BLOCK-1))
        with self.assertRaisesRegex(ValueError, 'domain'):
            c.group(struct.pack('<5h',129,0,0,0,0)*2048)
        for q in (-17,0,17,True):
            with self.assertRaisesRegex(ValueError, 'query'):
                c.intervals({}, {}, q)

if __name__ == '__main__':
    unittest.main(verbosity=2)
