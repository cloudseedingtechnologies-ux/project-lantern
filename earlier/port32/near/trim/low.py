"""Retain the independently constructed Q250 lower-precision branch."""
from pathlib import Path
import sys
N=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(N/'trim_safety'),str(N/'paired')]
import low_marks,export
def inputs():
    for j in range(1,5):yield ('lighter','copies'+str(j),'small',7,low_marks.data(copies=j),tuple(q for q in range(-16,17)if q),32)
if __name__=='__main__':
    p=Path(sys.argv[1]);p.mkdir(mode=0o700)
    export.write(p,inputs())
