"""Isolated driver for the recovered independent review. Use from any directory."""
import os,sys,runpy
from pathlib import Path
if not(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__):
    raise ValueError('use python3 -IBS')
if sys.argv[1:] not in (['records'],['bounded_rom'],['recount'],['setup_review'],['replay','new'],['replay','comparator']):
    raise SystemExit('expected records, bounded_rom, recount, setup_review, replay new or replay comparator')
p=Path(__file__).resolve().parent
os.chdir(p)
sys.path.insert(0,str(p))
sys.argv=sys.argv[1:]
runpy.run_path(str(p/(sys.argv[0]+'.py')),run_name='__main__')
