"""Independent rational reference. Consume submitted K,V,Q bytes, never the router's exp.
All decisive comparisons use fractions, including each captured binary64 value.
"""
import struct,collections,hashlib,math,csv,json
from fractions import Fraction as F
from pathlib import Path
from cases import need,wire,parse,freeze,sha
ZERO=bytes(256)
def qvec(row):
    vals=struct.unpack('<64f',row)
    need(all(math.isfinite(x) for x in vals) and row[0::4]==bytes(64) and row[1::4]==bytes(64),'not exact finite BF16')
    return tuple(F(x) for x in vals)
def exp_neg(x):
    need(0<=x<=1,'outside alternating bound')
    # Alternating partial sums at degrees 32 (upper) and 33 (lower).
    part=term=F(1)
    for n in range(1,33):
        term*=-x/n
        part+=term
    return part-term*x/33,part
def bounds(raw):
    magic,jobs,n,s,p,h=struct.unpack_from('<II4i',raw)
    need((magic,jobs,s)==(0x57313431,1,4),'unexpected format')
    offset=64+4*p
    need(struct.unpack_from('<d',raw,offset)[0]==.1,'tolerance')
    start=offset+48
    need(len(raw)==start+256*(2*n+h),'input length')
    k,v,q=start,start+n*256,start+2*n*256
    counts=collections.Counter((raw[i:i+256],raw[i+256*n:i+256*(n+1)]) for i in range(k,v,256))
    distinct=[(qvec(a),qvec(b),m) for (a,b),m in counts.items()]
    for i in range(h):
        query=qvec(raw[q+256*i:q+256*(i+1)])
        groups={}
        for key,val,multiplicity in distinct:
            score=sum(x*y for x,y in zip(query,key))
            group=groups.setdefault(score,[0,[F(0)]*64])
            group[0]+=multiplicity
            group[1]=[a+b*multiplicity for a,b in zip(group[1],val)]
        need(all(all(x==0 for x in g[1][1:]) for g in groups.values()),'target has multiple axes')
        means={a[0]/m for m,a in groups.values()}
        lo=hi=nl=nu=F(0)
        for score,(m,a) in groups.items():
            w0,w1=exp_neg(max(groups)-score)
            lo+=m*w0;hi+=m*w1
            nl+=min(a[0]*w0,a[0]*w1)
            nu+=max(a[0]*w0,a[0]*w1)
        need(lo>0,'mass lower bound')
        endpoints=[a/b for a in (nl,nu) for b in (lo,hi)]
        lower,upper=min(endpoints),max(endpoints)
        if len(means)==1:
            lower=upper=next(iter(means))
        yield dict(target=(lower,upper),mass=(lo,hi),score_count=len(groups))
def assess(z,lo,hi,tau):
    if z is None:return 'REFUSED'
    f=F(z)
    emin=0 if lo<=f<=hi else min(abs(f-lo),abs(f-hi))
    emax=max(abs(f-lo),abs(f-hi))
    ymin=0 if lo<=0<=hi else min(abs(lo),abs(hi))
    ymax=max(abs(lo),abs(hi))
    if emax<=tau*ymin:return 'CORRECT'
    if emin>tau*ymax:return 'WRONG'
    return 'UNRESOLVED'
def check_verdict(z,lo,hi):
    need(lo<=hi,'bad interval')
    ans=assess(z,lo,hi,F(1,10))
    need(ans==assess(z,lo,hi,F(.1)),'threshold sensitive')
    return ans
def check_controls():
    trials=[(1,1,1,'CORRECT'),(0,1,1,'WRONG'),(0,0,0,'CORRECT'),(None,0,0,'REFUSED'),
            (1,0,0,'WRONG'),(9,10,10,'CORRECT'),(-11,-10,-10,'CORRECT'),
            (12,10,10,'WRONG'),(1,0,1,'UNRESOLVED'),(-1,1,2,'WRONG')]
    for v,l,h,want in trials:need(check_verdict(v,F(l),F(h))==want,'reference control')
    return len(trials)
def classify(folder,out=None):
    folder=Path(folder)
    rows=[]
    summary={}
    all_refs={}
    for tag,j in freeze().items():
        request=wire(j);inputs=sha(request)
        refs=list(bounds(request))
        all_refs[tag]={'request_sha256':inputs,'bytes':len(request),'heads':[dict(lo=str(x['target'][0]),hi=str(x['target'][1]),mass_lo=str(x['mass'][0]),mass_hi=str(x['mass'][1])) for x in refs]}
        for build in ['original','original0','divider','guard','wide']:
            path=folder/build/(tag+'.bin')
            if not path.is_file():continue
            raw=path.read_bytes();ans=parse(raw,j)
            for head,r in zip(ans['heads'],refs,strict=True):
                z=head['z']
                lo,hi=r['target'];ml,mh=r['mass']
                verdict=check_verdict(z,lo,hi)
                need(verdict!='UNRESOLVED','insufficient reference precision')
                need(z is None or j['fmt']==0 or (struct.unpack('<f',struct.pack('<f',z))[0]==z and (j['fmt']==1 or struct.pack('<f',z)[:2]==b'\0\0')),'delivery format')
                rows.append(dict(build=build,case=tag,n=j['n'],pages=j['p'],fmt=['FP64','FP32','BF16'][j['fmt']],
                    head=head['head'],ok=ans['ok'],status=head['status'],verdict=verdict,z0=z,hex0=head['z_hex'],
                    target0_approx=float((lo+hi)/2),wrong_sign=bool(z is not None and ((z<0<lo) or (hi<0<z))),
                    mass_range='above65536' if ml>=65536 else ('above32768' if ml>32768 else ('up_to32768' if mh<=32768 else 'edge')),
                    b_repr=head['budget'][0],b_weight=head['budget'][1],b_prog=head['budget'][2],b_arith=head['budget'][3],b_output=head['budget'][4],
                    box01=ans['box01'],extra=ans['extra'],cold_value_bytes=ans['wire_V_bytes'],input_sha256=inputs,output_sha256=sha(raw),vector_sha256=head['vector_sha256']))
    for b in sorted({r['build'] for r in rows}):
        data=[r for r in rows if r['build']==b]
        summary[b]=dict(cases=len({r['case'] for r in data}),heads=len(data),correct=sum(r['verdict']=='CORRECT' for r in data),
                        wrong=sum(r['verdict']=='WRONG' for r in data),refused=sum(r['verdict']=='REFUSED' for r in data),
                        bad_sign=sum(r['wrong_sign'] for r in data))
    if out is not None:
        out=Path(out)
        out.mkdir(exist_ok=True,parents=True)
        with (out/'decisions.csv').open('w',newline='') as f:
            c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            c.writeheader();c.writerows(rows)
        for file,payload in [('bounds',all_refs),('summary',summary)]:
            (out/(file+'.json')).write_text(json.dumps(payload,indent=2,sort_keys=True)+'\n')
    return summary,rows
if __name__=='__main__':
    import sys
    print('reference controls',check_controls())
    print(json.dumps(classify(sys.argv[1],sys.argv[2])[0],indent=2))
