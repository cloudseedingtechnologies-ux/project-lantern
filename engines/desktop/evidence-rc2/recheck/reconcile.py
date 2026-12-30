"""Independent reconciliation of published, historical and synthetic records.
Only the named static data files are read from the Astra pass. No candidate execution.
"""
import csv,hashlib,io,json,math,os,struct,sys,zipfile
from pathlib import Path
from collections import Counter
from fractions import Fraction as F

def must(u,x):
    if not u:raise ValueError(x)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
    b=p.read_bytes();must(sha(b)==h,p.name);return b
def dump(p,b):
    with p.open('xb') as f:f.write(b)
    must(p.read_bytes()==b,'write')
def summary(p,r):dump(p,(json.dumps(r,sort_keys=True,indent=2)+'\n').encode())
def table(p,rows):
    f=io.StringIO();w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    dump(p,f.getvalue().encode('ascii'))
def lines(b):return list(map(json.loads,b.splitlines()))
def rec(b):return list(csv.DictReader(io.StringIO(b.decode('ascii'))))
def bind(rs,k):
    d={k(v):v for v in rs}
    must(len(d)==len(rs),'duplicate key');return d
def base(a,mode='mode'):return int(a['index']),a['stored_sha256'],a[mode],int(a['fallback'])
def load():
    root=Path(__file__).resolve().parent/'source'
    manifest=pin(root/'ASTRA-MANIFEST.sha256','e7a7156576f3dd42ac66fae765f015cd60a8ca79d8cd05ea71ada867eaff8543')
    rows=manifest.decode('ascii').splitlines();refs={x[66:]:x[:64] for x in rows}
    must(len(refs)==len(rows)==37,'inventory')
    names=['inputs/'+v+'.csv' for v in ('archived3708','watch324','historical_off744','Lantern_1164')]
    names+=['results/certificates/controls.csv','results/normalization.json','results/tail_guard.json','Build5_Math.md']
    return {Path(n).stem:pin(root/Path(n).name,refs['payload/'+n]) for n in names}
def bits(b,fmt):
    x=struct.unpack('<d',bytes.fromhex(b))[0]
    v=struct.pack('>d',x) if fmt=='FP64' else struct.pack('>f',x)
    if fmt=='BF16':must(v[2:]==b'\0\0','bfloat16 width');v=v[:2]
    return '0x'+v.hex()
def representable(v,mode):
    if mode=='FP64':return F(float(v))==v
    z=struct.pack('>f',float(v))
    return F(struct.unpack('>f',z)[0])==v and (mode=='FP32' or z[2:]==b'\0\0')
def check_guard():
    # Independent proof of ln 2. Tail of 2 atanh(1/3) at most 9/8 times first omitted.
    def hh(n):
        a=sum(F(2,(2*j+1)*3**(2*j+1)) for j in range(n))
        return a,a+F(9,8)*F(2,(2*n+1)*3**(2*n+1))
    for n,l,h in [(5,F(192,277),F(61,88)),(7,F(22713,32768),F(22714,32768))]:
        a,b=hh(n);must(l<a<b<h,'ln 2')
    return hh(30)
def band(g,A,mode,kind='small',bounds=None):
    if bounds:l,h=bounds
    elif kind=='astra':l,h=F(22713,32768),F(22714,32768)
    else:l,h=F(192,277),F(61,88)
    step={'FP64':1074,'FP32':149,'BF16':133}[mode]
    k=math.floor(g/h);s=A*F(2)**(step-k)
    a,b=g-k*h,g-k*l
    must(0<=a<=b and k>=0 and A>0,'structured inputs')
    # exp(-b) >= (2-b)/(2+b) since F(b)=(2+b)exp(-b)-(2-b)
    # has F(0)=0 and F'(b)=1-(1+b)exp(-b) >= 0.
    left=max(F(0),1-b if kind=='astra' else (2-b)/(2+b))
    lo=s*left/132;hi=s/(131*(1+a))
    first=max(1,math.ceil(9*lo/10));last=math.floor(11*hi/10)
    return dict(k=k,a=str(a),b=str(b),l=str(lo),h=str(hi),band_lo=str(9*lo/10),band_hi=str(11*hi/10),
                first=str(first),last=str(last),excluded=first>last)
def main(old,centers,choice,out):
    z=old/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip'
    pin(z,'bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279')
    with zipfile.ZipFile(z) as archive:
        take=lambda n:archive.read(z.stem+'/'+n)
        refs=lines(take('frozen/reference.jsonl'))
        indexes=lines(take('results/index.jsonl'))
        r=io.BytesIO(take('evidence/raw.txt'))
    chosen=lines(pin(choice/'proposal-1093.jsonl','86e40169a7fa154b7abc02d67b0ec88396279048282ca3a73e91874999e31a03'))
    orig=rec(pin(old/'reconciled/all-requests.csv','5c61394c845888a3bb2164b5f63e484ece482cb22fa054159db9aa395a2ee9a0'))
    led=lines(pin(centers/'center-ledger.jsonl','1a2793e51b0a895c1c7d57a4a83c2c608221975ed09be770d219390b9c802c1a'))
    materials=load()
    ext=bind(rec(materials['archived3708']),base)
    watch=bind(rec(materials['watch324']),base);off=bind(rec(materials['historical_off744']),base)
    astra=bind(rec(materials['controls']),lambda t:(int(t['index']),t['stored_sha256'],t['mode']))
    recovery=bind(rec(materials['Lantern_1164']),lambda t:(int(t['fixture']),t['stored_sha256'],t['format'],{'on':1,'off':0}[t['fallback']]))
    current=bind(orig,lambda t:base(t,'format'))
    must(len(refs)==len(chosen)==len(indexes)==618 and len(current)==3708 and set(current)==set(ext),'identities')
    must(set(watch)=={k for k,x in current.items() if x['rc1_full_pass_status']=='PASS'},'full keys')
    must(set(recovery)=={k for k,x in current.items() if x['feasible']=='PASS' and x['outcome']!='A'},'witness keys')
    must(set(off)=={k for k in recovery if not k[3]},'OFF keys')
    must({k[:3] for k in current}==set(astra) and len(astra)==1854,'controls')
    count=Counter();diag=Counter();attest=Counter();diffs=[];cases=[];offset=0
    for i,(f,idx,p) in enumerate(zip(refs,indexes,chosen)):
        tag,frame,q,src=r.readline().split()
        must((tag,frame)==(b'I',str(i).encode()),'raw order')
        qh=sha(bytes.fromhex(q.decode()));stored=sha(bytes.fromhex(src.decode()))
        wire=b''
        for t in range(8):
            a,b,c,n,s=r.readline().split()
            packet=b'' if s==b'-' and n==b'0' else bytes.fromhex(s.decode())
            must((a,int(b),int(c),int(n))==(b'P',i,t,len(packet)),'packet')
            wire+=struct.pack('<I',len(packet))+packet
        must(qh==f['query_fp32_sha256'] and p['stored']==stored==f['stored_sha256'] and p['index']==i and
             idx['reference_sha256']==sha((json.dumps(f,sort_keys=True,separators=(',',':'))+'\n').encode()),'inputs and reference')
        for j in range(6):
            mode=('FP64','FP32','BF16')[j//2];fb=1-j%2
            key=i,stored,mode,fb;oldrow=current[key];u=ext[key];a=astra[key[:3]]
            raw=r.readline();rec0=raw.split();declined=oldrow['outcome']=='R'
            must(rec0[:4]==[b'R',str(i).encode(),str(j//2).encode(),str(fb).encode()] and (rec0[4]==b'0')==declined,'return status')
            axis=f['active_coordinate']
            must((rec0[19:]==[b'-',b'-'])==declined,'refusal marker')
            zz=None if declined else bytes.fromhex(rec0[20].decode())
            native=idx['records'][j]
            must(native['key']==oldrow['rc1_request'] and oldrow['rc1_raw']==sha(raw),'request')
            v=dict(index=str(i),stored_sha256=stored,query_sha256=qh,wire_sha256=sha(wire),wire_offset=str(offset),wire_bytes=str(len(wire)),
                   mode=mode,fallback=str(fb),fixture=f['id'],archived_key=native['key'],archived_raw_sha256=sha(raw),archived_answer=native['answer'],
                   archived_proof_id=native['proof'],reference_sha256=idx['reference_sha256'],archived_z_sha256='' if declined else sha(zz),
                   archived_axis='',archived_accuracy=oldrow['accuracy'],archived_proxy=oldrow['proxy'],watch324=str(int(key in watch)),
                   historical_off744=str(int(key in off)))
            if not declined:
                x=F(struct.unpack_from('<d',zz,axis*8)[0]);v['archived_axis']=str(x.numerator)+'/'+str(x.denominator)
            if v!=u:raise ValueError((key,[(t,str(v.get(t))[:28],str(u.get(t))[:28]) for t in set(u)|set(v) if u.get(t)!=v.get(t)]))
            count['fields']+=len(v);count['rows']+=1
            count['withheld' if declined else 'returned']+=1
            for name,sub in [('watch',watch),('off',off)]:
                if key in sub:
                    rr=sub[key]
                    must(all(u[t]==rr[t] for t in ('stored_sha256','query_sha256','wire_sha256','wire_offset','wire_bytes')) and
                     (rr['prior_accuracy'],rr['prior_full'],rr['prior_route'],rr['original_record'],rr['attainable'])==
                     (oldrow['accuracy'],oldrow['rc1_full_pass_status'],oldrow['route'],sha(raw),oldrow['feasible']),'subset')
                    count[name]+=1
            new=p['modes'][mode];ok=new['deliver']
            must(ok==(oldrow['feasible']=='PASS')==(a['offline_outcome']=='WITNESS'),'feasibility')
            must((a['hypothetical_OFF_gain']=='1')==((i,stored,mode,0) in off),'projected set')
            if key in recovery:
                prev=recovery[key];label=prev['native_bits'];newword=bits(new['z'],mode)
                must(prev['prior']=={'W':'wrong','R':'refused'}[oldrow['outcome']] and
                     int(prev['coordinate'])==axis and prev['other_coordinates']=='all zero','recoveries')
                count['recovery_word_equal' if label==newword else 'recovery_word_diff']+=1
                if label!=newword:diffs.append(dict(index=i,format=mode,fb=fb,prior_word=label,proposal=newword))
            if fb==1:
                lo,hi=map(F,f['target'][:2])
                if ok:
                    y,E=F(a['signed_z']),F(a['E'])
                    must(E>=0 and representable(y,mode) and all(10*abs(y-t)<=abs(t) and abs(y-t)<=E for t in (lo,hi)),'Astra witness')
                    val=F(struct.unpack('<d',bytes.fromhex(new['z']))[0])
                    if y==val:attest['witness_equal']+=1
                    else:
                        must(max(abs(val-lo),abs(val-hi))<max(lo-y,y-hi),'different admissible witness')
                        attest['proposal_closer']+=1
                    attest['charge_11E']+=int(11*E<=abs(y))
                else:
                    must(a['signed_z']==a['E']=='','exclusion only')
                    attest['exclusion']+=1
                su=f['parameters']
                if su['family']=='tail' and F(su['amplitude']):
                    gp=F(su['gap']);amp=abs(F(su['amplitude']))
                    b=band(gp,amp,mode,'astra');small=band(gp,amp,mode)
                    for item in (b,small):
                        unit=F(2)**(-{'FP64':1074,'FP32':149,'BF16':133}[mode])
                        must(item['excluded']!=ok and all(F(item['l'])<=abs(t)/unit<=F(item['h']) for t in (lo,hi)),'guard vs exact target')
                    diag[mode+('_excluded' if b['excluded'] else '_continue')]+=1
                    cases.append(dict(index=i,mode=mode,gap=str(gp),amplitude=str(amp),status='EXCLUDED' if b['excluded'] else 'CONTINUE',
                                      first15=b['first'],last15=b['last'],first_small=small['first'],last_small=small['last']))
        for t in range(4):r.readline()
        offset+=len(wire)
    must(not r.read() and count['fields']==74160,'closed scope')
    norm=json.loads(materials['normalization'])
    got=sorted({(v['index'],v['max_index'][0],v['axis'],v['relative_sign'],v['stored_sha256']) for v in led if v['engine_path']=='tier1b' and v['maxima']==1 and v['historical']=='PASS'})
    must(got==sorted(map(tuple,norm['fixtures'])),'normalization populations')
    must(norm['all_324_center_diagnostic_without_basis_sharing']==dict(nonunit=252,undetermined=72),'records-only result')
    audit=json.loads(materials['tail_guard']);must(dict(diag)==audit['result'],'Astra totals')
    points=[t['index'] for t in cases if t['mode']=='FP64' and t['status']=='EXCLUDED' and int(t['first15'])>1]
    must(points==audit['new_exclusions_vs_first_guard'],'additional 12')
    g=F(712);x=F(1,1<<38);q=band(g,x,'FP64','astra');r0=band(g,x,'FP64')
    must({{'a':'r_lo','b':'r_hi','l':'lo','h':'hi'}.get(k,k):str(x) for k,x in q.items() if k!='excluded'}==audit['fp64_gap712_amp_2m38_units'],'Astra band')
    lo,hi=check_guard();grid=[]
    for j in range(1,19):
        d=1<<j;h=math.floor(d*lo);must(h==math.floor(d*hi),'dyadic')
        b=band(g,x,'FP64','astra',(F(h,d),F(h+1,d)))
        grid.append(dict(bits=j,**b))
    must([s['bits'] for s in grid if s['excluded']]==[15,16,17,18],'adjacent dyadics')
    must(len(points)==12 and len(cases)==648,'tail guard population')
    out.mkdir(mode=0o700)
    table(out/'exclusion-keys.csv',cases)
    summary(out/'different-witnesses.json',diffs)
    summary(out/'comparison.json',dict(historical=dict(count),watch_distinct=len({k[1:] for k in watch}),
            witnessed_per_switch=dict(attest),normalization_one_maximum_frames=len(got),per_switch_tail=dict(diag),
            original_wire_bytes=offset,minimum_dyadic_cases=grid,focus_extra=points,small_guard=r0,astra_guard=q,
            scope='Historical identities and synthetic outcome tests only. No Build 4 or 5 native result is inferred.'))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=5:raise SystemExit('usage: python3 -IBS reconcile.py OLD CENTERS NEAREST NEW_OUT')
    main(*map(Path,sys.argv[1:]))
