"""Check ideal floor sensitivity for the two late stress inputs."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
from check import check
from geometry import certify
if __name__=='__main__':
    print(json.dumps([certify(check((D/f'input{i}.raw').read_bytes()),330)for i in range(2)],indent=2,sort_keys=True))
