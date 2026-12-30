"""Separate, constructed regression cases. Do not pool with independent draws."""
from pathlib import Path
import os,sys,runpy
H=Path(__file__).resolve().parent;N=H.parent
sys.path[:0]=[str(N/'paired'),str(N/'side_review'),str(N/'zero_review')]
from export import need,write,digest
def cases():
    groups=(('zero_panel/generate.py','e72c9a6aa46198d71179235b7c66e0c59d5da8c1f721ef3b720f4135fdbdeffe','cases',15),
            ('zero_review/fixtures_signed.py','685740ac35a22157f4a6ce587536669edd97b3e67f544117f06ee37d8070ac1d','new_cases',5),
            ('side_review/controls.py','7ffca1d1933ccc2b5d64e369e255f9c45d7de2ba3a62f90ed8118de58be89f6b','cases',35))
    ticks=tuple(q for q in range(-16,17)if q)
    for k,h,func,n in groups:
        p=N/k
        need(digest(p.read_bytes())==h,'fixture')
        members=list(runpy.run_path(str(p))[func]())
        need(len(members)==n,'dimension')
        for name,b in members:yield 'fixed32',name,k.split('/')[0],7,b,ticks,32
if __name__=='__main__':
    os.umask(0o077)
    folder=Path(sys.argv[1]);folder.mkdir(mode=0o700)
    write(folder,cases())
