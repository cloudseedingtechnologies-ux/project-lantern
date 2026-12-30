"""Extra charge scenario. Separate each digit factor load and multiplication.
Leave the single comparator its original fused reads, an advantage for it."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import experiment,panel,transfer_job,anchors
from extension import Composed
class Separate(Composed):
    def __init__(self):
        super().__init__(15)
        self.cost+=len(self.widths)
if __name__=='__main__':
    base=panel.cases;transfer_job.old=base
    def both():
        yield from base()
        yield from transfer_job.transfer_cases()
    panel.cases=both
    anchors.BUDGETS+=(15,)
    experiment.program_list=lambda b,k:[anchors.Program(15,'single'),Separate()]
    experiment.job(15,Path(sys.argv[1]),'sensitivity')
