"""Decode only ROM bytes using a common interpreter. No experiment files are read."""
import sys
import hashlib
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anchors import Program
from extension import programs
from sharp import Tight
import panel
from ref.transfer import cases as transfer_cases

A, Q, R = 2**149, 2**160, 2**64


def check(test):
    if not test:
        raise ArithmeticError("ROM consistency")


def nearest(z, d=Q):
    # Round magnitude, then apply sign. Floor at a half tick and undo odd ties.
    check(0 < d <= Q and abs(z) < 2**383)
    k, rem = divmod(2*abs(z)+d, 2*d)
    if rem == 0:
        k -= k & 1
    return -k if z < 0 else k


def ceiling(z, d):
    return (z+d-1)//d


def lane(z):
    check(abs(z) < 2**191)
    return z


def answer(y, r, route, slots):
    lane(y)
    check(0 < r < Q//1024 and Q-r <= y <= 3*Q+r)
    return (max(Q, y-r), sorted((Q, y, 3*Q))[1], min(3*Q, y+r)), route, slots


def bucket(t, size):
    return (min(t, Q-1)*size) >> 160


class Image:
    def word(self, index):
        start = self.tail + index*24
        check(self.tail <= start <= len(self.blob)-24)
        return int.from_bytes(self.blob[start:start+24], 'big', signed=True)

    def __init__(self, blob):
        check(type(blob) is bytes and 128 <= len(blob) <= 8192)
        self.blob = blob
        self.mode = mode = blob[0]
        check(mode <= 5)
        cut = mode+1 if mode > 2 else 6
        self.error = int.from_bytes(blob[cut:cut+24], 'big', signed=True)
        check(0 <= self.error < Q//1024 and not any(blob[cut+24:128]))
        self.tail = 128
        if mode >= 3:
            self.widths = tuple(blob[1:cut])
            check(len(self.widths) == mode and all(x in (6,7) for x in self.widths))
            count = sum(2**x for x in self.widths)
            check(count == 320 and self.tail + 24*count == len(blob))
            return
        budget, self.k, b, self.n, self.m = blob[1:6]
        self.segments = 1 << b
        check(1 <= self.k <= 11 and self.n >= 2 and b <= 9)
        check(self.m == (0, 6, 5)[mode] and budget == mode+self.k+self.n)
        if mode:
            self.size = (0, 256, 1024)[mode]
            self.tail += 24*self.size if mode == 1 else self.size + 24*(max(blob[128:1152])+1)
            for addr in range(self.size):
                self.anchor(addr)
        check(self.tail + 24*(self.m+self.n*self.segments) == len(blob))

    def anchor(self, addr):
        pos = 128 + 24*addr if self.mode == 1 else 1152 + 24*self.blob[128+addr]
        check(pos+24 <= self.tail)
        pin = int.from_bytes(self.blob[pos:pos+20], 'big')
        p,q,a,b = self.blob[pos+20:pos+24]
        check(1 <= q <= 16 and q <= p < 3*q and a == b == 0)
        return pin,p,q

    def horner(self, x, start, size, scale):
        acc = lane(self.word(start+size-1))
        for i in range(start+size-2,start-1,-1):
            acc = lane(self.word(i) + nearest(acc*x))
        return lane(Q + nearest(acc*x, scale))

    def run(self, T):
        check(type(T) is int and abs(T) <= A)
        t = abs(T) * 2048
        if t == 0:
            return (Q,Q,Q), 'origin', 0
        if self.mode >= 3:
            size = 1 << sum(self.widths)
            cell = bucket(t,size)
            u = t-(2*cell+1)*(Q//(2*size))
            a = lane(R+nearest(u,4*(Q//R)))
            b = lane((Q>>1)+nearest(u*a,6*R))
            z = lane(Q+nearest(u*b))
            z = lane(Q+nearest(u*z))
            base = 0
            for width in self.widths:
                digit = (cell // (size >> width)) % (1 << width)
                size >>= width
                z = lane(nearest(z*self.word(base+digit)))
                base += 1 << width
            return answer(z, self.error, 'cell_'+str(cell), self.mode+5)
        if self.mode:
            pin, p, q = self.anchor(bucket(t,self.size))
            delta = t-pin
            if abs(delta)*(1024 if self.mode == 1 else 8192) <= Q:
                ratio = self.horner(delta, 0, self.m, R)
                z = nearest(ratio*p, q)
                return answer(z,10+ceiling(abs(delta)*12,R),f'{p}/{q}',self.mode+self.m+1)
        n = self.n
        start = self.m + n*bucket(t,self.segments)
        z = self.horner(t//(1<<self.k), start, n, Q)
        for _ in range(self.k):
            z = lane(nearest(z*z))
        r = ceiling(3*(self.error+3)*t,Q)+3*2**self.k
        return answer(z,r,'single',self.mode+n+self.k)


def machines():
    for b in (8,12,16,22):
        for arm in ('plain','single','direct','indexed'):
            yield 'main', b, arm, Program(b,arm)
    for b in (8,9,10,12,16,22):
        for arm, program in zip(('single','radix'), programs(b,'plus'), strict=True):
            yield 'extension', b, arm, program
    yield 'tight',10,'tight',Tight()


def main():
    original = [r[2] for r in panel.cases()]
    fresh = [r[2] for r in transfer_cases()]
    seams = set()
    for bits in (8,10,20,25,30):
        limit = 1 << bits
        for j in (0,1,2,3,limit//3,limit//2,limit-2,limit-1,limit):
            for offset in (-1,0,1):
                t = j*(A>>bits)+offset
                if 0 <= t <= A:
                    seams.update((t,-t))
    inputs = original + fresh + sorted(seams)
    result = {'original':len(original),'transfer':len(fresh),'seams':len(seams),
              'evaluations':len(inputs),'images':[]}
    signatures = hashlib.sha256()
    for section,b,name,machine in machines():
        blob = machine.rom
        decoded = Image(blob)
        peak = 0
        for t in inputs:
            actual = decoded.run(t)
            if actual != machine.bracket(t):
                raise ArithmeticError((section,b,name,t,actual,machine.bracket(t)))
            peak = max(peak,actual[2])
            check(actual[2] <= b)
            signatures.update(str((t,actual)).encode()+b'\n')
        result['images'].append([section,b,name,len(blob),peak,hashlib.sha256(blob).hexdigest()])
    result['comparisons'] = len(inputs)*len(result['images'])
    result['input_output_sha256'] = signatures.hexdigest()
    result['status'] = 'PASS'
    print(json.dumps(result,sort_keys=True,indent=1))


if __name__ == '__main__':
    main()
