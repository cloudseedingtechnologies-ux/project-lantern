"""Static evidence for the recorded 407 run. Never import, link or run the examined file.
Only external reader: GNU objdump, on the pinned file after SHA and ELF checks.
Inputs: extracted resume.1 root, a private regular non-executable file, fresh output."""
import hashlib, io, json, os, re, stat, struct, subprocess, sys, zipfile
from pathlib import Path

PROBE='eb34bd71ec5be95c64962766d6c1c8f154f012fce29e2ed98c087e6bd4156975'
RC1='bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'
OBS='6737ef3931e44b7158de0af4e3eaf6499d7664a53f97b4523be68a433f5f1445'
TIER='2047ee4a547b6743e15f9d763f19a78c2f8085ef003803d17e69ae4afcbbfb6f'
D=1<<112
def need(c,msg):
    if not c: raise ValueError(msg)
def h(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
    with p.open('xb') as f:f.write(b)
    need(p.read_bytes()==b,'reread')
def data(b):return (json.dumps(b,sort_keys=True,indent=2)+'\n').encode()

def provenance(old):
    p=old/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip'
    need(h(p.read_bytes())==RC1,'rc1 pin')
    with zipfile.ZipFile(p) as z:
        def rd(s):return z.read(p.stem+'/'+s)
        b=rd('evidence/capture.json')
        need(h(b)==OBS,'capture pin')
        r=json.loads(b)
        need(r['executable_sha256']==PROBE and r['exit_code']==0 and
             r['machine']=='x86_64' and r['fixtures']==618 and r['calls']==3708,'capture contract')
        need(h(rd('probe.cpp'))==r['observer_sha256'],'observer pin')
        w=rd('evidence/412_Lantern_W142_Carbon_V72_Research_Package.zip')
        need(h(w)==r['archive'],'412 pin')
        with zipfile.ZipFile(io.BytesIO(w)) as c:
            for k,v in r['header_sha256'].items():
                need(h(c.read('Lantern_W142_Carbon_V72_Research_Package/'+k))==v,'header')
        raw=hashlib.sha256()
        source=hashlib.sha256((618).to_bytes(4,'little'))
        with z.open(p.stem+'/evidence/raw.txt') as f:
            for i in range(618):
                row=f.readline();raw.update(row)
                tag,idx,q,t=row.split()
                need(tag==b'I' and int(idx)==i,'capture order')
                source.update(bytes.fromhex(t.decode()))
                for _ in range(18):raw.update(f.readline())
            need(not f.read(1),'trailing observations')
        need(raw.hexdigest()==r['raw_sha256'] and source.hexdigest()==r['input_stream_sha256'],'record hashes')
    return r

def checked_image(p):
    st=p.lstat()
    need(stat.S_ISREG(st.st_mode) and not st.st_mode&0o111,'need non-executable data file')
    b=p.read_bytes()
    need(len(b)==260448 and h(b)==PROBE,'different build')
    need(b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(3,62),'ELF64 x86-64')
    off=struct.unpack_from('<Q',b,40)[0]
    width,count,si=struct.unpack_from('<HHH',b,58)
    need(width==64 and si<count,'section table')
    secs=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*width) for i in range(count)]
    strs=b[secs[si][4]:][:secs[si][5]]
    byname={strs[s[0]:].split(b'\0',1)[0]:s for s in secs}
    x=byname[b'.text']
    need(x[3:6]==(0x1200,0x1200,0x365fd) and x[2]&4,'.text location')
    need(h(b[0x1200:0x377fd])=='fbf769b5ebabc114a984afff0f90bff492e83129f89a343157cb885f94320771','text')
    s=byname[b'.symtab'];names=secs[s[6]]
    table=b[names[4]:][:names[5]]
    functions={}
    for i in range(s[4],s[4]+s[5],s[9]):
        j,typ,_,nd,a,n=struct.unpack_from('<IBBHQQ',b,i)
        if typ&15==2 and nd and n:
            name=table[j:].split(b'\0',1)[0].decode()
            for key in ('main','26route_progressive_gate_v72E','32run_tier1b_kulisch_q112_head_v72E','31compute_outward_softmax_f64_v72E'):
                if name==key or key!='main' and name.startswith('_ZN15qforge_w142_v72'+key):
                    need(key not in functions,'ambiguous symbol')
                    functions[key]=(a,n)
    need(functions['main'][0]==0x1400 and functions['26route_progressive_gate_v72E']==(0x31800,0x5ffd)
         and functions['32run_tier1b_kulisch_q112_head_v72E']==(0x21080,0x2709)
         and functions['31compute_outward_softmax_f64_v72E'][0]==0x1c100,'routines')
    need(h(b[0x21080:0x23789])==TIER,'tier body')
    return b,functions

def records(b,fn):
    # Direct relative offsets in the archived PIE are independent of the run-time load base.
    calls={0x1978:0x31800,0x205c:0x31800,0x36133:0x21080,0x32b84:0x1c100}
    for addr,dest in calls.items():
        need(b[addr]==0xe8 and addr+5+struct.unpack_from('<i',b,addr+1)[0]==dest,'call target')
    for start,stop,digest in [
        (0x21632,0x217af,'692ef5471b02e32437f33470fa4c74af40092f7751abb7895fe75ebe7bee76e9'),
        (0x232c1,0x232de,'c0951cc208d36774860b5094cf5becf62c8f7ec92557bdd2e232c9507fd960e4'),
        (0x22659,0x22681,'27d6c6799720be6e5e42c04f3b64aa63a8d3aca2d04863659941e1800d7ceff0')]:
        need(h(b[start:stop])==digest,'unmatched arithmetic evidence')
    # Only objdump is invoked. The subject is opened as a data file.
    t=subprocess.run(['objdump','-d','-w','-M','intel','--no-show-raw-insn',str(fn.resolve())],
                     stdout=subprocess.PIPE,check=True,env={**os.environ,'LC_ALL':'C'},timeout=60).stdout.decode()
    rows={}
    for ln in t.splitlines():
        m=re.match(r'^\s*([a-f0-9]+):\s+(.+)$',ln)
        if m:rows[int(m[1],16)]=' '.join(m[2].split('<',1)[0].split('#',1)[0].split())
    for a,d in calls.items():need(rows[a]=='call '+format(d,'x'),'direct call')
    tier={a:v for a,v in sorted(rows.items()) if 0x21080<=a<0x23789}
    ins={0x2154f:'mov r14,QWORD PTR [rsp+0x40]',0x21554:'mov r15,QWORD PTR [rsp+0x48]',
         0x21632:'mov rax,QWORD PTR [rsp+0xe0]',0x21654:'je 216c3',0x2166b:'mov ecx,0x6f',
         0x216b3:'jae 21680',0x216c3:'mov rax,QWORD PTR [rsp+0x78]',0x216e9:'je 218e0',
         0x216ef:'mov r10,QWORD PTR [rsp+0xa0]',0x216f7:'mov r11,QWORD PTR [rsp+0xa8]',
         0x21705:'xor rcx,rax',0x21708:'xor rsi,rdx',0x2170b:'or rcx,rsi',0x2170e:'je 232c1',
         0x2171c:'mov ebp,0x6f',0x21730:'add rax,rax',0x21733:'adc rdx,rdx',0x2176f:'jae 21730',
         0x21771:'or rax,rdx',0x21774:'mov r8,QWORD PTR [rsp]',0x21778:'mov r9,QWORD PTR [rsp+0x8]',
         0x2177d:'setne al',0x21780:'movzx eax,al',0x21783:'add rsi,rax',0x21786:'adc rdi,0x0',
         0x21790:'shrd rcx,rdi,0x1',0x21795:'shr rbx,1',0x2179d:'and rax,rsi',0x217a0:'and eax,0x1',
         0x217a3:'add r8,rcx',0x217a6:'adc r9,rbx',0x217a9:'add r8,rax',0x217ac:'adc r9,rdx',
         0x232c1:'movabs rbx,0x800000000000',0x232cb:'xor ecx,ecx',0x232cd:'xor esi,esi',
         0x232cf:'movabs rdi,0x1000000000000',0x232d9:'jmp 21798',0x22659:'add QWORD PTR [rsp+0x50],0x10',
         0x2266c:'add QWORD PTR [rsp+0xc0],0x200',0x2267b:'jne 21632'}
    for a,w in ins.items():need(tier[a]==w,f'read at {a:x} {tier[a]!r}')
    # Check every explicit incoming branch into the midpoint window.
    edges=[]
    for a,op in tier.items():
        if op.startswith('j'):
            x=op.split()[1];need(re.fullmatch('[0-9a-f]+',x),'unexpected indirect jump')
            d=int(x,16)
            if 0x21632<=d<0x217af or 0x232c1<=d<0x232de:edges.append([hex(a),hex(d)])
    need(edges==[[hex(a),hex(d)] for a,d in [(0x21654,0x216c3),(0x2168f,0x216b0),
        (0x216b3,0x21680),(0x2170e,0x232c1),(0x2173f,0x2176c),(0x2176f,0x21730),
        (0x2267b,0x21632),(0x232d9,0x21798),(0x232f8,0x216c3)]],'control flow changed')
    inside=[hex(a) for a,v in rows.items() if 0x31800<=a<0x377fd and v=='call 21080']
    need(inside==['0x36133'],'router tier callsite')
    excerpt={a:v for a,v in rows.items() if a in calls or 0x21386<=a<0x217bf or
             0x21e70<=a<0x21eb0 or 0x22659<=a<0x22681 or 0x23226<=a<0x232fd or 0x36115<=a<0x36144}
    return dict(direct_calls={hex(k):hex(v) for k,v in calls.items()},router_call_to_tier=inside,
                tier_instruction_checks=len(ins),branches_to_midpoint_regions=edges,
                tier_body_sha256=TIER),''.join(f'{a:05x}  {v}\n' for a,v in sorted(excerpt.items())).encode()

def displayed_rule(num,den):
    # Integer model of the observed 112-iteration remainder recurrence. No instruction emulation.
    need(0<num<=den and den.bit_length()<=126,'ratio domain')
    if num==den:return D,0,D
    q=0;r=num
    for j in range(111,-1,-1):
        r*=2
        if r>=den:r-=den;q+=1<<j
        need(0<=r<den,'remainder')
    need((q,r)==divmod(num*D,den),'quotient')
    return q,r,q+int(r!=0)
def examples():
    res=[]
    for m in (1,2):
        lo=m*D;hi=lo+132-m
        centers=[]
        for n,a,b in ((m,D,D),(132-m,0,1)):
            low=a*D//hi
            q,r,u=displayed_rule(b,lo)
            mid=(low>>1)+(u>>1)+(low&u&1)
            need(mid==(low+u)//2,'midpoint')
            centers.append(dict(multiplicity=n,lower=low,upper_floor=q,remainder=r,upper=u,mid=mid,
                                radius=max(u-mid,mid-low)))
        delta=sum(x['multiplicity']*x['mid'] for x in centers)-D
        need(delta==(-66 if m==1 else -34),'worked case')
        res.append(dict(maxima=m,denominator=D,classes=centers,center_minus_one_numerator=delta))
    return res
def main(old,fn,out):
    r=provenance(old)
    b,f=checked_image(fn)
    ir,txt=records(b,fn)
    meta={'scope':'Static review of the compiler choice in this pinned observer only. No native execution or custody claim.',
          'receipt_sha256':OBS,'rc1_sha256':RC1,'observer_data_sha256':h(b),'observer_size':len(b),
          'observer_source_sha256':r['observer_sha256'],'raw_sha256':r['raw_sha256'],'input_stream_sha256':r['input_stream_sha256'],
          'compiler_in_receipt':r['compiler'],'symbols':f,'arithmetic':ir,'worked_cases':examples(),
          'interpretation':'Upper endpoint uses post-division remainder != 0. Exact equality writes D. Covers the two classes for historical tier pass rows, subject to recorded build and inputs.',
          'excerpt_sha256':h(txt)}
    out.mkdir(mode=0o700,exist_ok=False)
    save(out/'emission.json',data(meta));save(out/'arithmetic.txt',txt)
    print('Matched archived arithmetic and receipt',h(b),'Deltas',*[e['center_minus_one_numerator'] for e in meta['worked_cases']])
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS emission.py EXTRACTED_PARENT NONEXECUTABLE_DATA NEW_OUT')
    main(*(Path(s) for s in sys.argv[1:]))
