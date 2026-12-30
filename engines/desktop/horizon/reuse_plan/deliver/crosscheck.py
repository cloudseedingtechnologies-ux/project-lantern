"""Cross-check both selector traces against independent sums over the compact event files."""
from pathlib import Path
import lzma,json
here=Path(__file__).resolve().parent
def load(n):return json.loads((here/n).read_bytes())
def run():
    data=json.loads(lzma.decompress((here/'events.json.xz').read_bytes()))
    records=load('results.json')
    sweep={x['B']:x for x in load('sensitivity.json')}
    rows={}
    previous={}
    for budget,suffix in ((65536,''),(54400,'100')):
        groups=load('dispatch'+suffix+'.json')
        assert set(groups)==set(data)
        summary={}
        for opt in ('simple','prefix'):
            total=rd=signed_errors=stopped=full=fullreads=extra=sel=priceblind=0
            bank=0
            for k,v in groups.items():
                stream=data[k];j=stream['J'];m=stream['M'];p=stream['P'];h=stream['H'];calls=stream['calls']
                jp,mp=v['prefix']
                assert (h==len(calls) and h<=544 and j>=jp and m>=mp and j-jp>=m-mp)
                for i in range(1,545):
                    if i*(jp-mp)-257*(544-i)>budget:
                        assert i*j-544*m>budget
                method,fee,reads,packet,stop=v['paths'][opt]
                if k in previous:assert previous[k]==(method,packet)
                else:previous[k]=method,packet
                assert (method=='Orbit')==(h*j-544*m<=budget and j<=558 and 11*j+49*p<=22870)
                use=method=='Orbit'
                assert stop==(opt=='prefix'and h>=512 and h*(jp-mp)-257*(544-h)>budget)
                extra+=0 if use else sum(t[6]for t in calls)
                sel+=use;bank+=7122*use
                signed_errors+=sum(t[10 if use else 7]!=0 for t in calls)
                online=sum(t[8] if use else t[3]+t[6]for t in calls)
                traffic=sum(t[9] if use else t[4]for t in calls)
                stopped+=stop
                total+=fee+online;rd+=reads+traffic
                if h==544:full+=fee+online;fullreads+=reads+traffic
                priceblind+=min(stream['seal']+sum(t[3]+t[6]for t in calls),
                         65094+sum(t[8]for t in calls) if stream['eligible']else 10**12)
            s=sweep[budget]['observed125']
            assert total==s['shortCircuit'if opt=='prefix'else 'forecast']
            if opt=='prefix':assert rd==s['shortCircuitReads'] and stopped==s['rejectedByPrefix']
            assert sel==27 and extra==221361 and not signed_errors and priceblind==298149305
            assert total==sum(t['paths'][opt][1]for t in groups.values())+records['observed']['forecastQuery']
            summary[opt]=dict(cost=total,reads=rd,full=full,fullReads=fullreads,signAdd=extra,starts=bank,stops=stopped,signedErrors=signed_errors)
        rows[budget]=summary
    print(json.dumps(rows,indent=2,sort_keys=True))
if __name__=='__main__':
    if not __debug__:raise ValueError('disable optimization')
    run()
