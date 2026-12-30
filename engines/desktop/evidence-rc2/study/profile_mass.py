"""Enumerate observable arithmetic for historical Q112 tiers. No basis data."""
from arithmetic import D,F,words,word,need,interval,exppair,weight_charge,asbytes,packed
from functools import lru_cache
from math import comb
from collections import Counter

def serialized(y,p,c,bw):
    nom,z,b=words(y,p,c,bw)
    return (b''.join(map(asbytes,b)),packed(nom,c),packed(z,c))
@lru_cache(512)
def fits(m,relative_sign,direction,p,c,bw,recorded):
    """Group identical arithmetic by maximum early-read count e and nonmaximum count k.
    1 maximum: two choices per token. 2 maxima: only the maximum divisions are exact.
    Evaluate all six budgets and both 64-word arrays. Multiplicities count effective
    upper-endpoint profiles, not an empirical frequency, probability or native trace."""
    need(m in (1,2),'class')
    arr=[];hist=Counter();dot_to_masses={}
    for e in range(m+1):
        for k in range(132 if m==1 else 1):
            max_total=D-(66 if m==1 else 34)+e
            off=max_total+k-D
            weighted=max_total+relative_sign*k
            y=direction*F(weighted,D)
            rb=serialized(y,p,c,bw)
            equal=rb==recorded
            hist['all']+=1
            hist['same_vectors']+=int(rb[1:]==recorded[1:])
            hist['same_other_fields']+=int(rb[0][:24]+rb[0][32:40]==recorded[0][:24]+recorded[0][32:40])
            if not equal:continue
            profile_count=comb(m,e)*comb(131,k)
            arr.append((e,k,off,weighted-D,profile_count))
            dot_to_masses.setdefault(weighted,set()).add(off)
    need(arr and (0,0) in [t[:2] for t in arr],'no recorded-compiler fit')
    zero=[t for t in arr if t[2]==0]
    ambiguous=[i-D for i,v in dot_to_masses.items() if 0 in v and len(v)>1]
    need(hist['same_vectors']==hist['same_other_fields']==hist['all'],'unexpected additional signal')
    status='unresolved' if zero else 'excluded'
    if m==1 and relative_sign==1:
        need(len(arr)==131 and not zero and {i[2] for i in arr}==set(range(-66,0)),'constant result split')
    if m==1 and relative_sign==-1:
        need(len(arr)==264 and len(zero)==2 and set(ambiguous)=={-132,-130},'opposite split')
        need(sum(t[4] for t in zero)==comb(132,66),'multiplicity')
    if m==2:
        need(len(arr)==3 and not zero,'two maxima')
    return dict(classes=hist['all'],matched=len(arr),same_vectors=hist['same_vectors'],
                unit_pairs=[t[:2] for t in zero],compatible_profiles=str(sum(t[4] for t in arr)),
                compatible_unit_profiles=str(sum(t[4] for t in zero)),minimum_offset=min(i[2] for i in arr),
                maximum_offset=max(i[2] for i in arr),unit_status=status,
                same_dot_mixed_offsets=sorted(ambiguous)),tuple(arr)

def tier(gaps,v,c,p,observed):
    m=gaps.count(0)
    s=v[gaps.index(0)]
    need(m in (1,2) and s in (-1,1) and all(x==s for x,g in zip(v,gaps) if g==0),'max rows')
    other={x*s for x,g in zip(v,gaps) if g}
    need(len(other)==1 and other<={-1,1},'value classes')
    rel=int(next(iter(other)))
    exps=[exppair(g) for g in gaps]
    lo=max(D,sum(t[0] for t in exps));hi=sum(t[1] for t in exps)
    iv=[interval(a,b,lo,hi,False) for a,b,_ in exps]
    mids=[t[2] for t in iv]
    rad=tuple(t[3] for t in iv)
    inverted=sum(l>u for l,u,_,_ in iv)
    wraps=sum(tag=='ceiling_wrapped' for a,b,tag in exps)
    need(inverted==(m+wraps if wraps else 0),'reversal count')
    mass_q=sum(mids);yq=int(sum(a*b for a,b in zip(mids,v)))
    bw=weight_charge(rad,c)
    expected=serialized(F(yq,D),p,c,bw)
    if expected!=observed:
        raise ValueError(('budget or vector mismatch',[(j,t.hex()[:112],u.hex()[:112]) for j,(t,u) in enumerate(zip(expected,observed)) if t!=u]))
    info=dict(maxima=m,axis=c,direction=int(s),relative_sign=rel,wraps=wraps,reversed_intervals=inverted,
              numerator=mass_q,denominator=D,offset_q112=mass_q-D,dot_q112=yq,
              budget_little_endian_hex=expected[0].hex(),max_index=[i for i,g in enumerate(gaps) if g==0],
              method='pinned_post_division_model',order_scope='outside_historical_pass')
    arr=()
    if not wraps:
        need(mass_q==D-(66 if m==1 else 34),'actual-build center offset')
        alt=[interval(a,b,lo,hi,True) for a,b,_ in exps]
        need(tuple(t[3] for t in alt)==rad,'radius dependence')
        need(all(z[2]-x[2]==int(m==1 or g==0) for x,z,g in zip(iv,alt,gaps)),'class shifts')
        need(sum(x[0] for x in iv)<=D<=sum(x[1] for x in iv),'interval normalization')
        f,arr=fits(m,rel,int(s),p,c,bw,observed)
        info.update(order_scope=f['unit_status'],orders=f)
    return info,arr

def proof_examples():
    ans=[]
    for u,v in (((0,66),(1,67)),((1,65),(0,64))):
        def state(e,k):
            return dict(max_early=e,other_early=k,mass_offset=e+k-66,dot_offset=e-k-66)
        j,t=state(*u),state(*v)
        need(j['mass_offset']==0 and t['mass_offset']!=0 and j['dot_offset']==t['dot_offset'],'witness')
        ans.append([j,t])
    return ans
