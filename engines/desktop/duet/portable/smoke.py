"""Portable reader demonstration. Standard Python only."""
import json,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H/'delivery8'))
import demo,binding
from demo import need,duet
def main():
    results=[]
    for idx,w in [('08','0000 0000 0000 8001'),('09',''),('24',''),('25','be10 8000 8000 0000')]:
        p=H/'samples'/('duet'+idx)
        raw=p.with_suffix('.bin').read_bytes()
        pin=json.loads(p.with_suffix('.json').read_bytes())
        for m in duet.NAMES:
            z=demo.example(raw,1,24576,m,pin if m=='Duet'else None)
            need(z['receipt']['packet']==pin['packet']and z['receipt']['raw']==pin['raw'],'input')
            need(z['status']==('YES'if w else 'IMPOSSIBLE')and z['words']==w,'actual answer')
            client=duet.Client(raw,m,None if m=='DuetLocal'else duet.Session())
            paid=client.paid(1,z['online'])
            need(paid['denied']is None and paid['outcome']==z['status'],'exact budget')
            for cap in (z['online']-1,0):
                t=client.paid(1,cap)
                need(t['denied']and t['outcome']=='HOLD' and not t['words'],'refusal')
            results.append(z)
    print(json.dumps(results,sort_keys=True,indent=2))
if __name__=='__main__':main()
