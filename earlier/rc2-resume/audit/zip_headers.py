"""Validate the five pinned original archives including their ZIP64 local fields.
Specialized to the observed DEFLATE, non-streaming layout. Does not rewrite or extract.
"""
import hashlib,struct,json,zipfile,zlib,io
from pathlib import Path
def need(q,k):
    if not q:raise ValueError(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def sizes(c,u,extra,want_c,want_u):
    if c==u==0xffffffff:
        need(len(extra)==20,'ZIP64 extra length')
        tag,n,u,c=struct.unpack('<HHQQ',extra)
        need((tag,n)==(1,16),'ZIP64 extra identity')
        kind='local_zip64'
    else:
        need(0xffffffff not in (c,u) and not extra,'unsupported partial sizes')
        kind='ordinary'
    need((c,u)==(want_c,want_u),'central and local size disagreement')
    return kind
def run():
    here=Path(__file__).resolve().parents[1]
    files=json.loads((here/'surviving-source/imports-prefix.txt').read_text().strip().removeprefix('const FILES='))
    report={}; neg=[]
    for i,sub in [(1,'rc1'),(4,'grid'),(6,'review'),(9,'418'),(11,'legacy')]:
        item=files[i];fn=item['name']
        p=Path('inputs')/fn
        b=p.read_bytes()
        need(sha(b)==item['sha'] and len(b)==item['bytes'],'outer pin')
        if i!=9:
            check=Path(str(p)+'.sha256').read_bytes()
            need(sha(check)==files[i+1]['sha'] and check==(item['sha']+'  '+fn+'\n').encode(),'sidecar')
        q={'ordinary':0,'local_zip64':0,'sha256':sha(b),'expanded':0}
        end=0
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for m in sorted(z.infolist(),key=lambda x:x.header_offset):
                need(m.header_offset==end,'exact layout')
                sig,v,fl,method,t,d,crc,c,u,L,X=struct.unpack_from('<4sHHHHHIIIHH',b,end)
                pos=end+30
                need(sig==b'PK\3\4' and fl==m.flag_bits==0 and method==m.compress_type==8 and crc==m.CRC,'local header')
                need(b[pos:pos+L]==m.filename.encode('ascii'),'filename')
                extra=b[pos+L:pos+L+X]
                group=sizes(c,u,extra,m.compress_size,m.file_size)
                need(v==(45 if group=='local_zip64' else 20),'version')
                pos+=L+X
                end=pos+m.compress_size
                q[group]+=1
                dec=zlib.decompressobj(-15);raw=dec.decompress(b[pos:end],m.file_size+1)
                need(dec.eof and not dec.unused_data and not dec.unconsumed_tail and len(raw)==m.file_size and zlib.crc32(raw)==m.CRC,'raw body')
                q['expanded']+=len(raw)
                target=Path('verified')/sub/(m.filename.split('/',1)[1] if sub=='rc1' else m.filename)
                need(raw==target.read_bytes(),'extracted bytes')
            need(end==z.start_dir,'data boundary')
        q.update(CRC='PASS',local_vs_central='PASS',raw_deflate_vs_zipfile_extraction='byte-equal')
        report[sub]=q
    # In-memory controls for the two little-endian 64-bit sizes.
    extra=struct.pack('<HHQQ',1,16,128,67)
    need(sizes(0xffffffff,0xffffffff,extra,67,128)=='local_zip64','valid positive')
    for tag,e in [('missing extra',b''),('short field',extra[:-1]),('wrong compressed',extra[:12]+struct.pack('<Q',66)),('wrong expanded',extra[:4]+struct.pack('<Q',129)+extra[12:]),('fields swapped',struct.pack('<HHQQ',1,16,67,128))]:
        try:sizes(0xffffffff,0xffffffff,e,67,128)
        except ValueError as ex:neg.append([tag,str(ex)])
        else:raise ValueError('control did not fail '+tag)
    total=sum(r['local_zip64'] for r in report.values())
    need(total==73 and sum(r['ordinary'] for r in report.values())==99,'record counts')
    return {'scope':'Only these five pinned archives. The frozen JS sources command remains unchanged and fails on local ZIP64 placeholders. Its rc1 compare operation works independently.', 'checked':172,'local_zip64':total,'standard_local':99,'results':report,'synthetic_valid_accepted':1,'synthetic_invalid_rejected':neg}
if __name__=='__main__':print(json.dumps(run(),indent=2))
