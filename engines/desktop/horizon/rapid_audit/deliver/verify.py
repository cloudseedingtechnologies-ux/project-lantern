"""Read-only replay from the root of the enclosing research tree."""
import json,subprocess,sys,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from audit import need,sha,W
def limits():
    spans={}
    for i in range(-2048,2049):
        h,j=divmod(i,64);u,v=W[h+32],W[j+65]
        m=(u>>176)*(v>>176)
        a,b=divmod(u,1<<424);c,d=divmod(v,1<<248)
        z=a*c;lo=(z&((1<<336)-1))+(a*d>>248)+(c*b>>424)
        fields=dict(F105=(u>>429)*(v>>429),F348_wide=m,F348=m>>506,
                    a=a,b=b,c=c,d=d,z=z,cb=c*b,w=z>>336,lo=lo)
        for key,value in fields.items():
            bits=value.bit_length()
            L,H=spans.get(key,(bits,bits))
            spans[key]=min(L,bits),max(H,bits)
    need(spans==dict(F105=(481,492),F348_wide=(987,998),F348=(481,492),a=(243,254),b=(0,424),
              c=(425,425),d=(0,248),z=(667,678),cb=(0,849),w=(331,342),lo=(0,425)),'widths')
    return spans
def run():
    print('ROM bit-length intervals',json.dumps(limits(),sort_keys=True),flush=True)
    for key in ('audit','calls','boundary'):
        v=subprocess.check_output([sys.executable,'-IBS',str(D/(key+'.py'))])
        need(v==(D/(key+'.json')).read_bytes(),'record '+key)
        print('matched',key,sha(v),flush=True)
if __name__=='__main__':run()
