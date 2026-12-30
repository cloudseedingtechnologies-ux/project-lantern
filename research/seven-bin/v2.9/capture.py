"""Bind the intended challenge before the predecessor can prepend its paths."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import challenge
from raw_trial import run,pins,root,guard
guard(Path(challenge.__file__).resolve()==root/'challenge.py','generator identity')
if __name__=='__main__':
    pins('CAPTURE')
    run(Path(sys.argv[1]).resolve())
