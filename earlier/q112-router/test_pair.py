"""Small self-test for the isolated response check. Original files are read only."""
from pathlib import Path
import sys, tempfile, subprocess, struct
R=Path(__file__).resolve().parent
def run(path,expected,description):
    p=subprocess.run([sys.executable,'-IBS',str(R/'check_pair.py'),str(path)],capture_output=True)
    if p.returncode!=expected:
        raise RuntimeError((description, p.returncode,p.stdout,p.stderr))
    print(description, 'matched exit',expected)
def main():
    for name,code in [('original',2),('original0',2),('divider',0),('wide',0),('guard',3)]:
        run(R/'observed'/name/'04_pair.bin',code,name)
    with tempfile.TemporaryDirectory() as t:
        f=Path(t)/'trial.bin'
        data=(R/'observed/wide/04_pair.bin').read_bytes()
        for offset,fmt,value,expected,desc in [
            (1176,'d',0,2,'zero first coordinate'),
            (1176+8*63,'d',.5,2,'incorrect final coordinate'),
            (1176,'d',float('nan'),1,'nonfinite first coordinate'),
            (80,'i',255,1,'different page count'),
            (1704,'i',0,1,'inconsistent tier'),
            (1176,'d',1.1*2.7725115893565255e-17,4,'inconclusive boundary')]:
            m=bytearray(data)
            struct.pack_into('<'+fmt,m,offset,value)
            f.write_bytes(m)
            run(f,expected,desc)
        f.write_bytes(data[:-1])
        run(f,1,'incomplete record')
if __name__=='__main__': main()
