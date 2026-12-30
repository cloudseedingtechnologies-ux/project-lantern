"""Additional analytical Fold controls, separate from all challenge scores."""
import runpy, json, hashlib
from pathlib import Path
f=runpy.run_path(str(Path(__file__).with_name('fold.py')))
M=f['Meter']
check=f['check']
def wire(val):
    out=bytearray()
    for k,j in enumerate((-128,-100,100,128)):
        for x in range(-128,128):
            for h in range(2):
                row=(j,x+k%2,*val(h))
                out.extend(sum((r+128)<<(9*i) for i,r in enumerate(row)).to_bytes(7,'little'))
    return bytes(out).ljust(20480,b'\0')
def main():
    f['audit_bank']()
    tests=peak=mult=width=0
    cases=[(lambda h:(128,-128,1,-1),'YES','3f80 bf80 3c00 bc00',0),
      (lambda h:(0,0,0,0),'HOLD','',15),
      (lambda h:(128,(-1)**h,1,-1),'YES','3f80 0000 3c00 bc00',2)]
    for v,y,w,risk in cases:
        p,fees=f['prepare'](wire(v))
        check(p)
        for a,b in [(16,0),(-16,0),(0,16),(0,-16),(1,15),(1,-15),(-1,15),(-1,-15)]:
            res=f['ask'](p,a,b)
            check(res['done'] and (res['y'],res['words'],res['risk'])==(y,w,risk))
            peak=max(res['cost'],peak)
            mult=max(res['mult'],mult)
            width=max(res['width'],width)
            tests+=1
    S=1<<816
    g_count=0
    D=2048*S
    for e in range(127):
        for r in (128,129,254,255):
            for delta in (-1,0,1):
                # exact halfway or only one integer tick to either side
                t=(2*r+1)*(1<<e)*(D>>127)+delta
                m=M(800)
                y,w,risk=f['gate'](m,[D,t,-t,t,-t])
                check(y=='YES' and risk==15)
                g_count+=1
    # 1/10 decision, with true X in least units near 10/9 and 10/11
    for a in (9,11):
        d=a*(1<<824)
        for tick in (-(1<<160),-1,0,1,1<<160):
            m=M(800); v=10*(1<<(824-126))+tick
            y,w,risk=f['gate'](m,[d,v,v,v,v])
            check(y==('HOLD' if abs(tick)<=1 else 'YES' if tick*(a-10)>0 else 'IMPOSSIBLE'))
            check(not risk)
            g_count+=1
    print(json.dumps(dict(physical_controls=tests,physical_peak=peak,mult=mult,width=width,
          gate_only_controls=g_count,reader=hashlib.sha256(Path(__file__).with_name('fold.py').read_bytes()).hexdigest()),sort_keys=True))
if __name__=='__main__':main()
