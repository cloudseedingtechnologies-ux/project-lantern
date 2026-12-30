"""Post hoc 4 KiB sensitivity, same visits, traces, clocks excluded."""
import runpy,sys
from pathlib import Path
R=Path(__file__).resolve().parent
G=runpy.run_path(str(R/'firefly/run.py'))
w=G['A'].budget.__globals__
w['LIMIT']=4096
w['WAITS']=(0,1,4,16,64,256)
rows,setup=G['generate']()
G['need'](max(row['reserved'] for row in rows)<=4096,'small reserve')
G['need'](len(rows)==792,'small count')
sys.stdout.write(G['csvtext'](rows))
