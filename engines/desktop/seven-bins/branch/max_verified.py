"""Check a reachable worst case, including all 64 high midpoint lookups."""
from pathlib import Path
import sys,json
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"engineering"),str(R/"post"),str(R/"scripts")]
import lazy_check as lc
from truth import ref,sha,js,need
def main():
    rom=lc.quick.provision()
    image=lc.fast_center.s.provision()
    receipts=[]
    bypass=0
    for i in (512,513):
        for z in (0,32768):
            rows=[[0,j,[v+z]*64,1] for j in range(7) for v in (i,i+1)]
            b=ref.make_bank(rows)
            for t in (1,-1,1<<144,-(1<<144),1<<149,-(1<<149)):
                route,v=lc.lazy.decide(b,t,image,rom)
                if abs(t)==1<<149:
                    need(route=="centered" and v==lc.fast_center.decide(b,t,image) and v[0]==tuple([i+(i&1)+z]*64),"endpoint bypass")
                    bypass+=1
                    continue
                need(route=="filtered" and v[-1]==64 and v[2],"all coordinates")
                need(v==lc.lazy.delivery(b,t,image,rom,True),"eager")
                need(v[0]==tuple([i+(i&1)+z]*64) and lc.shadow(b,t,v)[0]==0,"ties")
                receipts.append((t,i,z,sha(js(v))))
    print(json.dumps(dict(status="PASS",calls=len(receipts),exact_ties=len(receipts)*64,
        endpoint_bypasses=bypass,high_lanes_per_call=64,tokens_per_call=14,outputs_sha256=sha(js(receipts))),sort_keys=True,indent=2))
if __name__=="__main__":main()
