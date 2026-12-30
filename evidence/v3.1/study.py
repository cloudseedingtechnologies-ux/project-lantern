"""Build deterministic transfer and compute ledgers. No calibrated equivalence between bytes and arithmetic."""
from pathlib import Path
import sys,csv,gzip,hashlib,io,itertools,struct,json
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import engine as E,cache31 as C
from engine import need,Q,h
B,T=E.methods
ARMS=[(m,b,p)for m in (B,T)for b in C.SIZES for p in ('lazy','fill')]
ORDERS=('draw','sorted','hot')
def seq(order,perm):return dict(draw=perm,sorted=Q,hot=perm[:4]*8)[order]
COUNTS='credits extra pages rom_bytes extra_pages extra_rom div wide attempts'.split()
LOCAL='miss fills used bytes_before bytes_after block_read block_write decoded reopened candidate_trials'.split()
def readcharges():
    cc={}
    with open(R/'charges.csv')as f:
        for r in csv.DictReader(f):
            for k in COUNTS+['setup','setup_rom','summary','total','peak','peak_mul']:r[k]=int(r[k])
            cc.setdefault((r['raw'],r['method']),{})[int(r['q'])]=r
    return cc
def execute(dest):
    dest.mkdir()
    cc=readcharges();truth=E.truth()
    img=hashlib.sha256();wire=bytearray()
    count=0
    with open(dest/'trace.csv.gz','xb')as o,gzip.GzipFile(filename='',mode='wb',fileobj=o,mtime=0,compresslevel=6)as z,io.TextIOWrapper(z,encoding='ascii',newline='')as f:
        fields=['panel','name','method','order','b','policy','n','q']+LOCAL+COUNTS+['gate2','promoted','hash_bytes','index_read','state_read','state_write','numeric_bits','peak_mul','chosen','calls_over']
        out=csv.writer(f,lineterminator='\n');out.writerow(fields)
        for panel,name,u,raw,order in E.inputs():
            prepared={}
            for m in E.methods:
                pk=E.pack(raw,m)
                need(h(pk)==cc[u,m][1]['aux_packet'],'packet')
                prepared[m]={q:E.run(pk,m,q)for q in Q}
                need(prepared[m]==truth[u],'uncached')
            for m,b,p in ARMS:
                for task in ORDERS:
                    ca=C.Cache(bytes.fromhex(u),b,p,m)
                    wanted={}
                    for n,q in enumerate(seq(task,order),1):
                        debits=[]
                        def ask(i):
                            need(i not in wanted,'duplicate compute')
                            debits.append(cc[u,m][i]);wanted[i]=prepared[m][i]
                            return wanted[i]
                        r,info=ca.step(q,ask)
                        need(r==truth[u][q] and len(debits)==info[1] and info[2]==len(wanted),'wrong query')
                        miss,_,used,before,after,read,write,decoded,reopen,trial=info
                        row=[sum(d[k]for d in debits)for k in COUNTS]
                        extra=[sum(d['attempts']==2 for d in debits),sum(d['stage']in ('marked','refined')for d in debits),
                            before-32+miss*(after-32),3+miss*(ca.base-44),before+47+read+miss*(before-32-read),miss*after,
                            max((d['peak'] for d in debits),default=0),max((d['peak_mul']for d in debits),default=0),
                            ('D' if write and write<(60*reopen+8)//8 else 'F' if write else '-'),
                            int(row[0]+row[1]>24576)]
                        out.writerow([panel,name,m,task,b,p,n,q,*info,*row,*extra]);count+=1
                    need(ca.all()==wanted,'incomplete final cache')
                    img.update(ca.root)
                    if m==B and p=='lazy'and task=='draw':
                        wire.extend(struct.pack('<H',len(ca.image))+ca.image+ca.root)
    need(count==221184,'event count')
    (dest/'archive.bin').write_bytes(wire)
    (dest/'binding.json').write_text(json.dumps(dict(archive=h(wire),all_final=img.hexdigest(),rows=count,
             trace=h(gzip.decompress((dest/'trace.csv.gz').read_bytes()))),indent=2)+'\n')
if __name__=='__main__':execute(Path(sys.argv[1]))
