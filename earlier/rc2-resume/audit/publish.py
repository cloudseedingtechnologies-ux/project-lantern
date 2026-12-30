"""Create a new private intake snapshot. Does not read candidate material."""
import hashlib,os,json,csv,struct,io,datetime
from pathlib import Path
def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok,why):
    if not ok: raise ValueError(why)
def write(k,b):
    with k.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(b==k.read_bytes(),'copy '+str(k))
def frame(f,wire,offset):
    start=offset;hs=[]
    for j in range(8):
        n=struct.unpack_from('<I',wire,offset)[0];offset+=4
        payload=wire[offset:offset+n]
        need(len(payload)==n and f['packet_lengths'][j]==n and sha(payload)==f['packet_sha256'][j],'packet '+str(j))
        offset+=n
        hs.append([j,n,sha(payload)])
    return offset,sha(wire[start:offset]),hs
def main():
    os.umask(0o077)
    dst=Path('pinned-intake');src=Path('verified/grid/payload')
    spec=json.loads((dst/'FREEZE.json').read_bytes())
    for k,h in [('INTAKE.md',spec['contract']),('examples.json',spec['samples']),('receiver.cjs','237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47')]:
        need(sha((dst/k).read_bytes())==h,k)
    table=list(csv.DictReader((src/'fixtures.csv').open()))
    ledger=[json.loads(l) for l in Path('verified/rc1/results/index.jsonl').read_bytes().splitlines()]
    raw=(src/'inputs.dat').read_bytes();wire=(src/'wire.bin').read_bytes()
    need(len(ledger)==len(table)==618 and sha(raw)=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167' and sha(wire)=='68698f5f223a1edf8e3dd478d31456a55a338ed1c8b17fc1f55f23cac20cfbdd','frozen source')
    requests=[];frames=[];cursor=0;uniq=set()
    for i,(r,l) in enumerate(zip(table,ledger)):
        need(i==l['index']==int(r['index']) and cursor==int(r['wire_offset']),'index or offset')
        x=raw[4+33920*i:4+33920*(i+1)];q=b''.join(b'\0\0'+x[j:j+2] for j in range(0,128,2))
        end,wireid,packets=frame(l['raw'],wire,cursor)
        need(end-cursor==int(r['wire_bytes']),'framing')
        for k,v in [('stored_sha256',sha(x)),('query_sha256',sha(q)),('wire_sha256',wireid)]:need(v==r[k]==l['raw'][k],k)
        frames.append(dict(index=i,stored_sha256=sha(x),query_sha256=sha(q),wire_sha256=wireid,packets=packets))
        cursor=end;uniq.add(sha(x))
        for m in ('FP64','FP32','BF16'):
            for b in (1,0):requests.append([i,sha(x),m,b,sha(q),wireid])
    need(cursor==len(wire) and len(uniq)==570 and len(requests)==3708,'coverage')
    s=io.StringIO();w=csv.writer(s,lineterminator='\n');w.writerow(['index','stored_sha256','format','fallback','query_sha256','reference_wire_sha256']);w.writerows(requests)
    write(dst/'REQUESTS.csv',s.getvalue().encode())
    write(dst/'FRAME-IDENTITIES.jsonl',b''.join((json.dumps(f,sort_keys=True,separators=(',',':'))+'\n').encode() for f in frames))
    doc=dict(published_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='local private branch only, no new candidate outcomes received or opened',protocol=spec['contract'],sample=spec['samples'],receiver=sha((dst/'receiver.cjs').read_bytes()),routes=sha((dst/'ROUTES.md').read_bytes()),wire=sha(wire),stream=sha(raw),requests_per_route=len(requests),distinct_tensors=len(uniq),distinct_settings=len(uniq)*6,frames=618,packets=618*8,public_store_policy='Verify stored bytes and observed framing independently. The reference wire hash identifies the common input, never an inferred capture.',carbon='separate',build4_zip='b4d5127277217261455bc5f92a36a2a7b117e5e44a23188e1c6644c8e4e61749',legacy_cobalt_jsonl='925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478')
    write(dst/'PUBLICATION.json',(json.dumps(doc,indent=2)+'\n').encode())
    inv=''.join(sha(p.read_bytes())+'  '+p.relative_to(dst).as_posix()+'\n' for p in sorted(dst.rglob('*')) if p.is_file())
    write(dst/'SHA256SUMS',inv.encode())
    print(sha(inv.encode()),doc)
if __name__=='__main__':main()
