"""Additional control from the separately archived matched streams."""
from source import TRIAL,load,need,bank,identity,margin
import json,lzma,math,gzip
def cases(src):
    raw=lzma.decompress(load(TRIAL/'raw.jsonl.xz','7a98061b9393642760f65ac45699161a2e9e29b623013174a4e10484ca241b58'))
    saved=gzip.decompress(load(TRIAL/'paired.jsonl.gz','831b010a0c742bdefb0a75409facc97015bf742899cc78a9902358b88f483228'))
    archive=iter(map(json.loads,saved.splitlines()))
    reader,ref,img=src[:3];i=0
    for l in raw.splitlines():
        tick,h,rows=json.loads(l)
        b=bank(rows);w=(1,)+(0,)*63
        need(sum(r[3]for r in rows)==47264 and b==ref.make_bank(rows),'pair bank')
        for s in (1,-1):
            r=next(archive)
            t=s*tick
            if s<0:
                b=b[::-1]
                rows=[[e,6-j,v,c]for e,j,v,c in rows]
            need(identity(rows)==r['raw']and t==r['T']and identity(b)==r['bank'],'pair identity')
            vote=reader.decide(b,t,img)
            q=ref.solve(b,t)
            f=margin(b,t,w)
            want='NO' if h else 'YES'
            need(identity(vote)==r['policies']['centered'][3] and identity(q)==r['oracle'],'pair receipt')
            need(identity(f)==r['margin'] and f==tuple(vote[6])and tuple(q['words'])==w==tuple(vote[0]),'pair signs')
            need(want==vote[1]==r['status'] and bool(q['feasible'])==(not h)and vote[8]=='series'and vote[3],'pair verdict')
            a=tick//math.gcd(tick,1<<149);k=149-(tick//a).bit_length()+1
            m=min(168,(820//(6*a).bit_length())*2)
            yield dict(label='pair'+want,index=i,case=r['raw'],a=a,k=k,m=m,words=w,near=True,
                       f=f,proof=vote[-1],rule='series',status=want)
            i+=1
    need(i==108 and next(archive,None)is None,'pair count')
