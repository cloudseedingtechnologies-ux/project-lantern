"""Stress public-image binding and a one-unit correction on an authentic high call."""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import reader as R
import common as C
import stride as S
from stride import need,branch
from inputs import read
from finite import Direct


def refuse(fn):
    try:
        fn()
    except ValueError:
        return 1
    raise ValueError('missed deliberate alteration')


def example(folder):
    base=R.Program('Common')
    t=base.table
    for stream,raw in read(folder/'new'):
        if not stream['name'].startswith('demand'):
            continue
        p=branch.seal(raw)
        n,mask,prop,l,r=branch._HEADER.unpack_from(p)
        rows=branch._decode(p,n,l,r)[0]
        for q in stream['queries']:
            inc=branch._STEPS[abs(q)-1]
            a=branch._box(p,q,'Branch102')
            if a[3] not in ('refined','marked'):
                continue
            for key,v in rows:
                i=256-key if q<0 else key
                if i<2:
                    continue
                index=((abs(q)-1)*256+i-1)*4
                code=int.from_bytes(t.directory[index:index+4],'little',signed=True)
                delta=code>>10
                if delta==0:
                    continue
                b=bytearray(t.directory)
                b[index:index+4]=(code+1024).to_bytes(4,'little',signed=True)
                changed=replace(t,directory=bytes(b))
                good=branch._high(inc,q<0,rows)
                bad=C.high(inc,q<0,rows,abs(q)-1,changed,Direct(),[])
                if good[0]!=bad[0]:
                    return stream,raw,p,q,a,i,delta,index,base,changed,bad[0]-good[0]
    raise ValueError('control missing')


def main(folder):
    s,b,p,q,a,i,delta,index,base,changed,diff=example(folder)
    need(refuse(lambda:R.Program('Common',R.image(changed))),'one digit')
    need(R.image(base.table)!=R.image(changed),'changed table')
    miss=C.charged(p,q,changed)
    correct=base.bind(b,p)(q)
    claims=[]
    for policy in [*S.POLICIES,'Common']:
        runner=R.Program(policy)
        data=R.image(runner.table)
        trusted=R.Program(policy,data)
        need(trusted.table==runner.table,'rebuild')
        ask=trusted.bind(b,p)
        out=ask(q)
        need(out['box']==a[:3] and out['words']==correct['words'] and out['outcome']==correct['outcome'],'reproduction')
        check=ask(q,out['credits']-1)
        need(check['outcome']=='HOLD' and not check['words'] and check['denied'],'denial')
        altered=bytes([p[0]^1])+p[1:]
        wrong=data[:-1]+bytes([data[-1]^1])
        n=sum(refuse(f)for f in [
            lambda:R.Program(policy,wrong),lambda:R.Program(policy,data[1:]),
            lambda:runner.bind(b,altered),lambda:runner.bind(b[:-1]),
            lambda:ask(0),lambda:ask(True),lambda:ask(17),lambda:ask(q,-1),lambda:ask(q,24577)])
        claims.append(dict(policy=policy,image=hashlib.sha256(data).hexdigest(),rejections=n,
                           credits=out['credits'],words=out['words'],decision=out['outcome']))
    return dict(raw=s['raw'],name=s['name'],q=q,t=i,offset=index,delta=delta,
             increment=1,denominator_increment=diff,changed_image_rejected=True,
             unsafe_word_equal=correct['words']==miss['words'],unsafe_status_equal=correct['outcome']==miss['outcome'],
             unsafe_box_equal=correct['box']==miss['box'],policies=claims)


if __name__=='__main__':
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,indent=2))
