import struct,subprocess
from fractions import Fraction as F
from pathlib import Path
def run(bin):
 raw=struct.pack('<4I4fd2f',0x56363252,2,2,1,1,4,0,8,0,2**-29,3*2**-32)
 Path('case.bin').write_bytes(raw)
 subprocess.run(['./'+bin,'--eval-v62-readout-cert-bin','case.bin','out.bin'],check=True)
 row=struct.unpack_from('<6I',Path('out.bin').read_bytes(),16)
 print(bin,row,'exact target logits in 2^-30 units',2+4*F(3,4),8*F(3,4))
 return row
if __name__=='__main__':run('v62')
