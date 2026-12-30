"""Independent selected-entry Quartz low-limb verification.

verify_extra(rows,q,base,tree,event) checks a completed extra vote. The caller
audits prices, selection, and the first trace event. No producer imports.
"""
from collections import Counter
from pathlib import Path
from runpy import run_path

ROOT=Path(__file__).resolve().parent.parent
Q=run_path(str(ROOT/'quartz_review/audit.py'))
T,G,S=Q['T'],Q['G'],Q['S']
need=Q['need']
DM,DN=Q['DM'],Q['DN']
# The low bit of entry byte 26 is part of the original 9-bit numerator drop.
_CELL=b'\xff'*26+b'\x01\xff'
_KEEP=int.from_bytes((_CELL*18+bytes(8))*30+_CELL*4+bytes(400),'little')


def _centers(rows,q):
    axis=Q['_canonical']()[1]
    a,b=q
    d=c0=c1=c2=c3=0
    for x,y,i,j,k,l in rows:
        weight=axis[2048+a*x]*axis[2048+b*y]
        d+=weight
        c0+=i*weight
        c1+=j*weight
        c2+=k*weight
        c3+=l*weight
    return tuple(z//(1<<124) for z in (d,c0,c1,c2,c3))


def _layout(page,code):
    need(1<=code<=96,'not a selected code')
    width,index=(4,code-1) if code<=32 else (2,code-33)
    views=[page]
    offsets=[]
    for j in range(5):
        pos=width*(5*index+j)
        if pos<400:
            slot,offset=31,112+pos
        else:
            part,within=divmod(pos-400,8)
            slot,offset=1+part,504+within
        need(1<=slot<=31 and offset+width<=512,'limb address')
        offsets.append(512*(slot-1)+offset)
        if slot not in views:views.append(slot)
    return width,offsets,views


def _box(fields,shifts,mask):
    out=[]
    for j,(v,s) in enumerate(zip(fields,shifts,strict=True)):
        if j and (mask>>(j-1))&1:
            out.append((0,0))
        else:
            error=DN if j else DM
            out.append((v*(1<<s)-error,(v+1)*(1<<s)+error-1))
    return out


def _verify(rows,q,base,tree,e):
    need(type(rows)in (list,tuple) and len(rows)==2048,'rows')
    need(len(base)==len(tree)==15872,'tree length')
    need((int.from_bytes(base,'little')^int.from_bytes(tree,'little'))&_KEEP==0,
         'changed protected ordinary bit')
    groups=T['_project'](rows,q)
    truth=T['_prepared'](groups)
    mask=sum(1<<j for j in range(4) if all(not z[j] for _,_,z in groups))
    i,j=divmod(Q['INDEX'][q],18)
    at=512*i+28*j
    code=tree[at+26]>>1
    width,offsets,visits=_layout(i+1,code)
    bits=width*8
    centers=_centers(rows,q)
    db=centers[0].bit_length()-40
    nb=max(0,max(map(abs,centers[1:])).bit_length()-39)
    # nb < 32 implies tiny unmasked coordinates, hence a conclusive first vote.
    need(310<=db<=321 and bits<=nb<=329,'invalid ordinary exponents')
    shifts=(db,nb,nb,nb,nb)
    coarse=tuple(t//(1<<s) for t,s in zip(centers,shifts,strict=True))
    expected=b''.join(t.to_bytes(5,'little',signed=k>0) for k,t in enumerate(coarse))
    expected+=nb.to_bytes(2,'little')+bytes([((db-310)<<4)|mask])
    need(base[at:at+28]==expected,'ordinary cell')
    tagged=expected[:26]+bytes([expected[26]+2*code,expected[27]])
    need(tree[at:at+28]==tagged,'changed high field or mask')
    need(e['visits']==visits and e['opens']==[] and e['denied'] is None,'physical reads')
    need(e['attempts']==2 and len(e['trace'])==2,'completed second vote')
    ordinary=_box(coarse,shifts,mask)
    prior,ok,_=G['gate'](ordinary)
    need(not ok and not Q['_exclude'](ordinary,prior,mask,Counter()),'ordinary decision was not HOLD')

    # The limb is an unsigned remainder even for a negative numerator.
    fields=[]
    refined=tuple(s-bits for s in shifts)
    for x,s,high,pos in zip(centers,refined,coarse,offsets,strict=True):
        quotient=x//(1<<s)
        limb=int.from_bytes(tree[pos:pos+width],'little')
        need((high<<bits)+limb==quotient,'incorrect low limb')
        fields.append(quotient)
    box=_box(fields,refined,mask)
    need(all(a<=x<=y<=b for (a,b),(x,y)in zip(ordinary,box,strict=True)),'refinement nesting')
    lo,hi=zip(*box[1:])
    need(truth.contains(*box[0],lo,hi,S),'true containment')
    vote=e['trace'][1]
    need(vote['scale']==S and vote['box']==box,'refined interval')
    words,ok,_=G['gate'](box)
    need(vote['words']==words and vote['ok'] is ok,'proposal or gate')
    if ok:
        need(e['outcome']==e['status']=='YES' and e['words']==words,'delivery')
        need(e['negative'] is None and vote.get('negative') is None,'unexpected rejection')
        need(truth.check(words)[0]=='PASS' and truth.feasibility=='POSSIBLE','unsafe delivery')
    else:
        bad=Q['_exclude'](box,words,mask,Counter())
        need(e['status']=='HOLD' and e['words']==() and
             e['outcome']==('IMPOSSIBLE' if bad else 'HOLD'),'nondelivery')
        for cert in (e['negative'],vote['negative']):
            need(cert['nonzero'] is (mask!=15) and cert['impossible'] is bad,'negative flags')
        if bad:need(truth.feasibility=='IMPOSSIBLE','false exclusion')
    return True


def verify_extra(rows,q,base,tree,event):
    """Return True for a valid selected native event, otherwise raise ValueError."""
    try:
        return _verify(rows,q,base,tree,event)
    except (KeyError,IndexError,TypeError,AttributeError,OverflowError) as exc:
        raise ValueError('invalid selected event') from exc
