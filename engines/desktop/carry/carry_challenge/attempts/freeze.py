"""Collect the selected integer recipes. Run inside this directory."""
from ast import literal_eval
from pathlib import Path

def best(fname,prefix):
    return next(line for line in Path(fname).read_text().splitlines() if line.startswith(prefix))

a=best("one.txt","OK 3 1 (175, 350, 75)")
b=best("harder.txt","OK 54435354434")
c=best("thread.txt","OK 33333233333")
A,B,C=literal_eval(a[a.index('[['):])
F,G,X=literal_eval(b[b.index('(['):])
M,S=literal_eval(c[c.index('(['):])
record=max((line.split() for line in Path('slope.txt').read_text().splitlines() if int(line.split()[0])==102),key=lambda words:float(words[1]))
print('_CARRY_H =',repr(record[-1].rstrip('0')))
print('_PIVOT_H =',repr(b.split()[1]))
print('_PIVOT_D =',repr(b.split()[2]))
print('_HINGE_D =',repr(c.split()[1]))
print('\n_STEPS = {')
for label,steps in [('A',A),('B',B),('C',C),('F',F),('G',G),('X',X),('M',M),('S',S)]:
    print(f'    {label!r}: (')
    for term in steps:print('        '+repr(term)+',')
    print('    ),')
print('}')
