"""Export just the 618 ordered v1.3.0-rc1 physical fixtures. No numerical results."""
import hashlib as h,sys,json,io,struct,csv
from pathlib import Path

def check(ok):
    if not ok:raise ValueError('input identity')
def digest(b):return h.sha256(b).hexdigest()
def main(kit,dst):
    raw=kit/'evidence/raw.txt';idx=kit/'results/index.jsonl'
    with raw.open('rb') as f:check(h.file_digest(f,'sha256').hexdigest()=='8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66')
    check(digest(idx.read_bytes())=='ac11ebb21823b4f4030b8fd528f4d9edc7f4b17d0c2606312b8f68170c8ae7ce')
    u32=lambda n:struct.pack('<I',n)
    inputs=bytearray(u32(618));wire=bytearray();rows=io.StringIO()
    writer=csv.writer(rows,lineterminator='\n')
    writer.writerow('index stored_sha256 query_sha256 wire_sha256 wire_offset wire_bytes'.split())
    seen=set()
    with raw.open(encoding='ascii') as fp,idx.open(encoding='ascii') as ip:
        for i in range(618):
            a=[next(fp).split() for _ in range(19)]
            item=json.loads(next(ip));r=item['raw']
            check(item['index']==i and a[0][:2]==['I',str(i)])
            q,b=map(bytes.fromhex,a[0][2:])
            check(len(b)==33920 and len(q)==256 and digest(q)==r['query_sha256'] and digest(b)==r['stored_sha256'])
            check(q==b''.join(b'\x00\x00'+b[j:j+2] for j in range(0,128,2)))
            seen.add(digest(b))
            framed=bytearray()
            for j in range(8):
                row=a[1+j];check(row[:3]==['P',str(i),str(j)])
                p=bytes.fromhex(row[4]) if row[4]!='-' else b''
                check(len(p)==int(row[3]) and digest(p)==r['packet_sha256'][j])
                framed.extend(u32(len(p))+p)
            check(digest(framed)==r['wire_sha256'])
            writer.writerow([i,digest(b),digest(q),digest(framed),len(wire),len(framed)])
            inputs.extend(b);wire.extend(framed)
        check(not fp.read() and not ip.read() and len(seen)==570)
    check(digest(inputs)=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167')
    dst.mkdir(mode=0o700)
    for name,blob in [('inputs.dat',inputs),('wire.bin',wire),('fixtures.csv',rows.getvalue().encode())]:
        (dst/name).write_bytes(blob)
        print(digest(blob),name)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
