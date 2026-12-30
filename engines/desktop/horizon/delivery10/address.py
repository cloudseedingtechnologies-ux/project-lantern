"""Post-draw caller fix. JSON decodes a pair as a list, but the frozen physical oracle
accepts only tuples. No numerical function, output or selection rule is changed.
"""
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'meridian11'))
import trial,pin
from assay import truth
def physical(rows,address):
    if type(address)is not list or len(address)!=2 or any(type(t)is not int for t in address):
        raise ValueError('invalid query')
    return truth(rows,tuple(address))
if __name__=='__main__':
    pin.check()
    trial.truth=physical
    trial.main(*map(Path,sys.argv[1:]))
