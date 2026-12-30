"""Post-score controls only. All translations and both directions; no selected cases omitted."""
from pathlib import Path
import sys,json
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from compare import abel,check,meter,digest,wire,build,referee,need,save
import local
from collections import Counter
def run(out):
    rom=meter.table()
    r=[];hist=Counter()
    for q in (-16,16):
        for k in range(-128,128):
            u,v=(65,-63) if q>0 else (-63,65)
            rows=[(k,u,0,0,0),(k+1,v,0,0,0)]+[(0,0,0,0,0)]*2046
            h=wire(rows);t,_=build(h,7);ref=referee.reference(rows,q)
            x=dict(k=k,q=q,raw=digest(h))
            for label,reader in [('A',abel),('local',local)]:
                tr=reader.seal(t,13)
                if label=='local':
                    fields=list(local.unpack(tr[:512]))
                    need(fields[1][3:]==(k,0) and fields[1][0]==0,'anchor bound')
                    need(fields[1][2][0]==2<<31,'signed constant')
                    for j,w in enumerate(fields[1][2][1:],1):
                        num=(v<<31);den=128**j
                        need(-den<=2*(num-w*den)<den,'signed translated moment')
                z=reader.read(tr,rom,q,True)
                check(z,ref);need(z['reason']!='budget','budget')
                hist[(label,z['reason'])]+=1
                x.update({label+'_'+a:y for a,y in [('words',' '.join('%04x'%w for w in z['words'])),('stage',z['reason']),('credits',z['credits']),('div',z['units']['FloorDiv']),('slots',len(z['visits'])),('upper',z['trace'][-1]['upper'])]})
            r.append(x)
    save(out,r);print(hist)
if __name__=='__main__':run(Path(sys.argv[1]))
