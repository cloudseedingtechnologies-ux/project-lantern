"""Regrade the historical Split controls by original raw identity and ordered address."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from freeze import check,ROOT,need,digest
from assay import score
SOURCE=ROOT/'orbit_prior'/'deliver'
need(digest(SOURCE/'cohort.py')=='615e1a0e378fe396cb8d0aac308821f11f1b553de119384b387c28cfaefe5879','historical loader')
sys.path.insert(0,str(SOURCE))
import cohort
def old(part):
    check()
    index=cohort.metadata()
    need(len(index)==125 and sum(x['queries']for x in index.values())==61499,'archive scope')
    need(part in (0,1,2),'section')
    for i,(panel,name,family,rows,calls) in enumerate(cohort.cases()):
        if i%3!=part:continue
        orig=index[panel,name]
        yield f'past{i:03}','prior-'+orig['group'],name,family,rows,[(u['a'],u['b']) for u in calls],None,calls,orig
if __name__=='__main__':score(old(int(sys.argv[1])),Path(sys.argv[2]),False)
