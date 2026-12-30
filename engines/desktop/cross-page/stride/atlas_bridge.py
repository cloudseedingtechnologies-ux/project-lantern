"""Resolve old absolute 'study' to oblique.study before invoking its pinned Atlas wrapper."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial as t
if __name__=='__main__':
    os.umask(0o077)
    t.seed()
    sys.modules['study']=t.s
    a=t.s.get('oblique/atlas_run.py','all_grid')
    a.matrix=t.matrix
    a.run('new',Path(sys.argv[1]))
