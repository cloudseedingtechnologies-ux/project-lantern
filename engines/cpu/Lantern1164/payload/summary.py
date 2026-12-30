"""Compact list of actual recoveries and a separate format exclusion check."""
import sys, csv, io, struct
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from recheck import capture,PARENT
from stream import check,parse_row,read,sha
U={'FP64':1074,'FP32':149,'BF16':133}
WIDTH={'FP64':8,'FP32':4,'BF16':2}
def table(rows):
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode()
def review(kit,bundle,save=False):
    old=csv.DictReader(io.StringIO(read(kit/'results/rows.csv',PARENT).decode()))
    new=csv.DictReader(io.StringIO((bundle/'all_calls.csv').read_text()))
    obs,_=capture(bundle)
    answers=[];exclusions=[];tot=Counter()
    for k,(o,n) in enumerate(zip(old,new,strict=True)):
        if k%6==0:
            check(obs.readline().startswith(b'I ') and obs.readline().startswith(b'P '),'observation')
        r=parse_row(obs.readline(),k%6)
        mode=r['mode'];idx=k//6
        check(o['index']==n['index']==str(idx) and mode==o['mode']==n['mode'] and
              o['fallback']==n['fallback']==str(int(r['fallback'])),'grid identity')
        check(n['stored_sha256']==o['stored_sha256'] and n['reference_sha256']==o['reference_sha256'],'evidence')
        tl,th=F(o['target_lo']),F(o['target_hi'])
        check(tl<=th and (tl*th>0 or tl==th==0),'target sign')
        base=dict(fixture=idx,name=o['fixture'],format=mode,fallback='on' if r['fallback'] else 'off',prior=n['old'])
        if not r['ok']:
            a,b=sorted((abs(tl)*(1<<U[mode]),abs(th)*(1<<U[mode])))
            check(a>0 and n['new_full']=='NO_DELIVERY','nonzero refusal')
            # Magnitudes of all representable numbers are integer multiples of u.
            # The entire tolerance band lies strictly between two successive multiples.
            m=(9*a)//10
            check(10*m<9*a and 11*b<10*(m+1),'open grid exclusion')
            tot[mode,m]+=1
            exclusions.append(dict(**base,quantum='2^-'+str(U[mode]),lower_multiple=m,upper_multiple=m+1,
                                   target_lo_in_quanta=str(a),target_hi_in_quanta=str(b),proof_id=n['proof']))
            continue
        check(n['new_full']=='PASS','certification')
        check((n['old_accurate_identical']=='0')==(n['old']=='accurate' and o['proxy']=='FAIL'),'changed baseline')
        if n['requested']!='1':continue
        c=int(n['active']);z=struct.unpack('<64d',bytes.fromhex(r['z']))
        check(not any(z[:c]+z[c+1:]) and sha(bytes.fromhex(r['native']))==n['native_sha256'],'whole answer')
        p=F(z[c]);mx=max(abs(1-p/t) for t in (tl,th)) if tl else None
        if mx is None:check(not p,'true zero')
        else:check(mx<=F(1,10),'relative error')
        # Directed decimal ceiling to 9 places in percentage units.
        m=-((-mx*100*10**9)//1) if mx is not None else 0
        pct=str(m//10**9)+'.'+str(m%10**9).zfill(9) if mx is not None else 'exact zero'
        w=WIDTH[mode];word=int.from_bytes(bytes.fromhex(r['native'])[c*w:c*w+w],'little')
        answers.append(dict(**base,coordinate=c,returned=repr(z[c]),native_bits='0x'+format(word,'0'+str(w*2)+'x'),
                            other_coordinates='all zero',relative_error_ceiling_percent=pct,
                            pre_output_radius=repr(struct.unpack('<6d',bytes.fromhex(r['budget']))[-1]),full_evidence='PASS',
                            proof_id=n['proof'],stored_sha256=n['stored_sha256']))
    check(len(answers)==1164 and len(exclusions)==960 and k==3707 and not obs.read(),'counts')
    check(tot=={('FP64',0):72,('FP32',0):432,('BF16',0):432,('FP64',3):24},'exclusions')
    for name,items in [('Lantern_1164.csv',answers),('exclusions.csv',exclusions)]:
        p=bundle/name;data=table(items)
        if save:
            with p.open('xb') as out:out.write(data)
        else:check(p.read_bytes()==data,'table '+name)
    print('Exact grid exclusions by format and lower multiple of the smallest step',dict(tot))
if __name__=='__main__':review(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:]==['--write'])
