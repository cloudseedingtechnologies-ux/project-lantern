"""Additional exploratory work. Keep these diagnostics out of the frozen panel score."""
from pathlib import Path
import sys,subprocess
root=Path(__file__).resolve().parents[1]
for name,dst in [('midpoint','midpoint.json'),('sweep','sweep.json'),('scale','scale.csv'),('separator','separator.json')]:
    got=subprocess.run([sys.executable,'-IBS','post/'+name+'.py'],cwd=root,capture_output=False,stdout=subprocess.PIPE,check=True).stdout
    if got!=(root/'evidence'/dst).read_bytes():raise ValueError(name)
    print('matched',dst,flush=True)
