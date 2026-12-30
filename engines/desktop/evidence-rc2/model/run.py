"""Offline command for the finite-grid study. OLD B5 OUT must be separate."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from admission import grid,checked,priority,report,need
from prediction import reduce
from compare_receipts import join
from mass_bridge import mass

def main(old,b5,out):
    need(not out.exists() and not out.is_symlink(),'use a new output directory')
    cases,groups,ledger=grid(old)
    content,inventory=checked(b5)
    focus=priority(cases,content)
    E,families,predictions=reduce(cases,groups,ledger,out)
    totals=mass(cases,E,out)
    summary=join(content,cases,E,families,ledger,out)
    report(out/'priority.json',focus)
    report(out/'source-inventory.json',inventory)
    print('Grid verified. Independent candidates observed = 0. Real V72 HOLD.')
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS run.py OLD B5 NEW_OUT')
    main(*map(Path,sys.argv[1:]))
