"""Optional regeneration from the private Desktop Strand 1.0.0 ZIP and EE3.1 roots."""
import json,csv,sys,zipfile,hashlib,io
from pathlib import Path
def read(p,d):
    x=Path(p).read_bytes()
    if hashlib.sha256(x).hexdigest()!=d:raise ValueError(p)
    return x
def main(zpath,ee31):
    old=set()
    z=read(zpath,'a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb')
    with zipfile.ZipFile(io.BytesIO(z))as archive:
        for folder in ('old','new','panel7','snew'):
            x=archive.read('Lantern-Desktop-Strand-v1.0.0/records/'+folder+'/streams.json')
            old.update(t['raw']for t in json.loads(x))
    if len(old)!=1727:raise ValueError('Strand history')
    base=Path(ee31)
    old.update(read(base/'ref/prior.txt','6df6dbda04a07012971ff47da72ab124a5206ba6a7f3a22683845a5fd9bb1153').decode().splitlines())
    for f,d in (('ref/truth.csv','b0b778e20dcbf9f10ded8b918f74b8a415c289adfbae120d7ad30ebe2a150447'),
                ('crossover/scan.csv','49b7f65a4d03d0174d5aa885fd5bafcf40bfb364a4f6910bc9cc16c8fa02d360')):
        old.update(t['raw']for t in csv.DictReader(read(base/f,d).decode().splitlines()))
    print('\n'.join(sorted(old)))
if __name__=='__main__':main(*sys.argv[1:])
