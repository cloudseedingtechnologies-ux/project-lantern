"""Independent rc2 resume.1 interoperability checks, stdlib only.

python3 -IBS routes_headers.py /path/to/Lantern-rc2-resume.1
Read only file metadata for the five ZIPs, plus the BF16 and wire streams inside
the builder grid ZIP. Never import producer code or open a challenge record.
No candidate decisions, acquisition evidence or continuous custody are inferred.
"""
import csv, hashlib, io, json, struct, sys, zipfile
from collections import Counter
from pathlib import Path

def require(cond,tag):
    if not cond: raise ValueError(tag)

def digest(data): return hashlib.sha256(data).hexdigest()
def canonical(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def commit(name,obj): return digest(b'lantern/rc2/'+name.encode('ascii')+b'\n'+canonical(obj)+b'\n')
def jsonlines(b):return list(map(json.loads,b.splitlines()))
def rows(b):return list(csv.DictReader(io.StringIO(b.decode())))

def headers(p):
    # No member payloads opened here. Examine local data widths, not archive size.
    ordinary=zip64=matches=0
    with zipfile.ZipFile(p) as z,p.open('rb') as src:
        for item in z.infolist():
            src.seek(item.header_offset)
            sig,version,flags,method,time,date,crc,csize,usize,nlen,xlen=struct.unpack('<4s5H3I2H',src.read(30))
            require(sig==b'PK\x03\x04' and not flags&8 and crc==item.CRC,'known layout only')
            src.seek(nlen,1)
            extra=src.read(xlen)
            matches+=int((csize,usize)==(item.compress_size,item.file_size))
            if 0xffffffff in (csize,usize):
                zip64+=1
                while extra:
                    tag,n=struct.unpack_from('<HH',extra)
                    data,extra=extra[4:4+n],extra[4+n:]
                    if tag==1:break
                else:raise ValueError('expected ZIP64 fields')
                if usize==0xffffffff:usize,=struct.unpack_from('<Q',data);data=data[8:]
                if csize==0xffffffff:csize,=struct.unpack_from('<Q',data)
            else:
                ordinary+=1
            require((csize,usize)==(item.compress_size,item.file_size),'resolved sizes')
    return dict(ordinary=ordinary,zip64=zip64,matched_32bit_local_rule=matches,
                matched_after_resolution=ordinary+zip64)

def sample(read,data):
    # Reconstruct synthetic fixture 28 frame and original tagged obligations.
    fetch=lambda name:read('pinned-intake/sample/'+name)
    candidate=json.loads(fetch('bundle.json'))
    for k in ['source','adapter','build','policy']:
        require(candidate[k]==digest(fetch(k+'.bin')),'component pin')
    frame,=jsonlines(fetch('inputs.jsonl'))
    i=frame['index'];raw=data[4+33920*i:4+33920*(i+1)]
    q=bytes.fromhex(frame['query']);parts=list(map(bytes.fromhex,frame['parts']))
    require(i==28 and frame['codec']=='kv8' and b''.join(parts)==raw[128:] and len(parts)==8,'kv8')
    require(q==b''.join(b'\0\0'+raw[j:j+2] for j in range(0,128,2)),'query')
    wire=b''.join(struct.pack('<I',len(s))+s for s in parts)
    calls=jsonlines(fetch('observations.jsonl'))
    links=jsonlines(fetch('anchors.jsonl'))
    traces=jsonlines(fetch('traces.jsonl'))
    require(len(calls)==2 and {r['req']['fallback'] for r in calls}=={True,False},'sample roster')
    for x,link,trace in zip(calls,links,traces,strict=True):
        req=dict(v=2,suite='411-A1-64x132-4-128-1-1/10',index=i,stored=digest(raw),query=digest(q),
                 codec=frame['codec'],packets=[[j,len(s),digest(s)] for j,s in enumerate(parts)],
                 wire=digest(wire),format='FP64',fallback=x['req']['fallback'],candidate=candidate)
        require(canonical(req)==canonical(x['req']),'expected request')
        k=commit('request',req)
        body=commit('answer',dict(k=k,answer=x['answer']))
        require(trace==dict(k=k,body=body,observed=x['answer']),'native record shape')
        external=digest(canonical(trace))
        w=x['witness']
        require((w['kind'],w['request'],w['response'],w['trace'])==('synthetic-control',k,body,external),'witness')
        evidence=commit('witness',dict(k=k,body=body,witness=w))
        expected=dict(k=k,body=body,external=external,evidence=evidence)
        require(expected==link=={k:x[k] for k in expected},'sample binding')
    return dict(index=i,linked_calls=len(calls),codec=frame['codec'],internal_answer_paths=[v['answer']['route'] for v in calls],
                acquisition_route=None,observed_native_provenance=False)

def control_scope(frames,requests):
    # New illustrative per-acquisition evidence. Distinct from frozen rc2.
    # Hold the frame, candidate quartet and verification result constant on
    # purpose. Only the route-specific capture and its association distinguish them.
    routes=('WIRE','PUBLIC_STORE')
    controls=Counter()
    samples={}
    def verdict(obs,expected):
        if obs is None or expected is None: return 'HOLD'
        if any(k in obs and obs[k]!=expected[k] for k in expected): return 'FAIL'
        return 'PASS' if obs==expected else 'HOLD'
    pin=[digest(('demo-'+s).encode()) for s in ('source','adapter','build','policy')]
    for i,frame in enumerate(frames):
        reqs=requests[6*i:6*i+6]
        calls=[digest(canonical(['illustration',pin,q])) for q in reqs]
        require(len(set(calls))==6,'distinct settings')
        proof=digest(canonical(['shared example',i]))
        caps=[dict(index=i,acquisition=r,candidate=pin,canonical_frame=digest(canonical(frame)),
                   observed_capture=digest(canonical(['demo',i,r,frame])),proof=proof,calls=calls)
              for r in routes]
        for cap,other in zip(caps,reversed(caps)):
            # The external manifests are independent in real use. Here they
            # are hypothetical frozen records, not evidence of two captures.
            tests={'complete_scoped_shared_proof':(cap,'PASS'),
                'other_route':(other,'FAIL'),
                'wire_equals_store_output_no_anchor':(None,'HOLD'),
                'missing_proof':({k:v for k,v in cap.items() if k!='proof'},'HOLD'),
                'mismatched_physical_capture':(dict(cap,observed_capture=other['observed_capture']),'FAIL'),
                'repeated_setting':(dict(cap,calls=calls[:-1]+calls[:1]),'FAIL'),
                'missing_scope':({k:v for k,v in cap.items() if k!='acquisition'},'HOLD')}
            for test,(obs,result) in tests.items():
                require(verdict(obs,cap)==result,test)
                controls[test+'_'+result]+=1
        if i in (8,24):samples[i]=caps[0]
    require(frames[8]['stored_sha256']==frames[24]['stored_sha256'] and verdict(samples[8],samples[24])=='FAIL','index identity')
    return dict(scope='Synthetic controls only. A shared proof is checked against a distinct anchor per acquisition and fixture.',tests=controls,same_tensor_other_index='FAIL')

def main(root):
    m=(root/'SHA256SUMS').read_bytes()
    require(digest(m)=='1ff2837cc839ee2fd2528cd5113e692f0588e1d2422ff456adccfe95a305c2c0','resume.1 inventory')
    pins=dict((k,d) for d,k in (l.split('  ',1) for l in m.decode().splitlines()))
    def read(k):
        b=(root/k).read_bytes();require(digest(b)==pins[k],k)
        return b
    js=read('pinned-intake/receiver.cjs')
    require(digest(js)=='237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47' and
            b'l(loc+18)===cs&&l(loc+22)===us' in js,'reader size comparison')
    # Metadata only for the four non-grid archive files. Do not open their members.
    archives={k:headers(root/k) for k in pins if k.startswith('inputs/') and k.endswith('.zip')}
    require(len(archives)==5,'five headers')
    total={k:sum(d[k] for d in archives.values()) for k in next(iter(archives.values()))}
    require(total['matched_after_resolution']==172 and total['zip64']==73 and total['matched_32bit_local_rule']==99,'ZIP counts')
    grid,=[k for k in archives if k.startswith('inputs/LanternInputs-')]
    with zipfile.ZipFile(io.BytesIO(read(grid))) as z:
        data=z.read('payload/inputs.dat');wire=z.read('payload/wire.bin')
    require(data[:4]==struct.pack('<I',618) and len(data)==4+618*33920,'inputs')
    frames=jsonlines(read('pinned-intake/FRAME-IDENTITIES.jsonl'))
    reqs=rows(read('pinned-intake/REQUESTS.csv'))
    missing=rows(read('route-study/unpaired.csv'))
    require(len(frames)==618 and len(reqs)==len(missing)==3708,'roster')
    pos=0;settings=set();passing=set();ok=0
    for i,frame in enumerate(frames):
        raw=data[4+33920*i:4+33920*(i+1)]
        q=b''.join(b'\0\0'+raw[j:j+2] for j in range(0,128,2))
        start=pos;parts=[]
        for j in range(8):
            n,=struct.unpack_from('<I',wire,pos);pos+=4
            part=wire[pos:pos+n];require(len(part)==n,'framing')
            parts.append([j,n,digest(part)]);pos+=n
        expected=dict(index=i,stored_sha256=digest(raw),query_sha256=digest(q),packets=parts,wire_sha256=digest(wire[start:pos]))
        require(expected==frame,'physical frame commitments')
        for j in range(6):
            r=reqs[6*i+j];miss=missing[6*i+j]
            expected=dict(index=str(i),stored_sha256=digest(raw),query_sha256=digest(q),
                reference_wire_sha256=frame['wire_sha256'],format=['FP64','FP32','BF16'][j//2],fallback=str(1-j%2))
            require(expected==r and all(r[k]==miss[k] for k in ('index','stored_sha256','format','fallback')),'schedule')
            require(all(miss[k]=='INCOMPLETE' for k in ('build4_WIRE','build4_PUBLIC_STORE','carbon413')),'measured?')
            s=(r['stored_sha256'],r['format'],r['fallback'])
            settings.add(s)
            if miss['archived_full']=='PASS':ok+=1;passing.add(s)
    require(pos==len(wire) and (len(settings),ok,len(passing))==(3420,324,252),'counts and byte consumption')
    print(json.dumps(dict(archive_metadata=archives,combined=total,
      observed_in_resume_1=dict(pinned_requests=len(reqs),physical_frames=len(frames),packet_hashes=8*len(frames),
        unique_settings=len(settings),archived_passing_keys=ok,archived_passing_settings=len(passing),native_candidate_pairings=None,
        unpaired_per_acquisition=len(missing),status='HOLD'),
      original_synthetic_sample=sample(read,data),simulated_associations=control_scope(frames,reqs),
      limits='Header comparison is metadata-only. The fixed input grid is the only ZIP opened for payload data. Scopes here are illustrative. Independent capture pins and numerical review remain necessary.'),
      sort_keys=True,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
