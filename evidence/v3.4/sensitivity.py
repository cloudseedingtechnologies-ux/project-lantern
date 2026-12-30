"""Follow-up stress, fixed schedule seed and data. Re-price each nonflat probe, then re-admit."""
import sys,struct,csv,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
B=root/'bridge'
sys.path.insert(0,str(B))
from frames import *
import run as proto
src=(B/'server.py').read_text()
need(H(src.encode()).hex()==json.loads((B/'freeze.json').read_text())['bridge/server.py'],'server')
# Instantiate the same reviewed server with a new constant tariff.
def priced(fee):
    code=src.replace('1+2*n+8*p.bit_count()',f'1+2*n+{8+fee}*p.bit_count()')
    code=code.replace('a.cost=1+2*n;last',f'a.cost=1+2*n+{fee}*len(by);last')
    need(code!=src,'tariff')
    ns={};exec(compile(code,'sensitivity_server','exec'),ns)
    return ns['run']
def main():
    ev=dict(proto.traces(bytes.fromhex(json.loads((B/'draw.json').read_text())['seed'])))['fast']
    orig={(t['style'],t['flow']):t for t in csv.DictReader((B/'costs.csv').read_text().splitlines())
           if (t['trace'],t['method'],t['policy'])==('fast','latest','reuse')}
    ids={};rs=[];base=prepare('flat')
    want=[base[2][8*x:8*x+8] for t,x in ev]
    for style,fees in [('flat',[0]),('uniform',[0]),('dyad',[0]),('any',[0,1,2,3,4])]:
        setup=prepare(style)
        for fee in fees:
            for flow in ('push','pace'):
                log=bytearray()
                c,d=priced(fee)(setup,ev,'reuse',64,'latest',flow,log)
                if not fee:need(d==orig[style,flow]['ledger'],'baseline')
                a=set()
                for i,(q,t,x,g,s,f,r,y) in enumerate(struct.iter_unpack('>IIHIIIB8s',log)):
                    need(ev[i]==(q,x) and t>=q,'id')
                    if not r:
                        need(y==want[i] and t<g<=s<f<=t+2048,'answer')
                        if W._read(int.from_bytes(y,'little'))[0]=='YES':a.add(i)
                need(c['YES']==len(a),'counts')
                prev=ids.setdefault(flow,a)
                rs.append(dict(style=style,fee=fee,flow=flow,YES=len(a),NO=c['IMPOSSIBLE'],declined=c['declined'],
                    original_YES=c['original_YES'],retained=len(a&prev),gained=len(a-prev),lost=len(prev-a),
                    service=c['service'],end=c['end'],probes=c['probes'],external=c['external'],yes_per_s=c['yes_per_s'],sha=d))
    b=S.table(rs);p=root/'sensitivity.csv'
    if '--create' in sys.argv:
        with p.open('xb')as f:f.write(b)
    need(p.read_bytes()==b,'sensitivity')
    print('PASS repriced overlays',len(rs))
if __name__=='__main__':main()
