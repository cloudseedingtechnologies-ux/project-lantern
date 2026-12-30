"""Replay new 14-tick bound against all populations. No post-verdict corrections."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import experiment,panel,transfer_job
from sharp import Tight
if __name__=='__main__':
    base=panel.cases
    transfer_job.old=base
    def both():
        yield from base()
        yield from transfer_job.transfer_cases()
    panel.cases=both
    experiment.program_list=lambda b,k:[Tight()]
    experiment.job(10,Path(sys.argv[1]),'tight')
