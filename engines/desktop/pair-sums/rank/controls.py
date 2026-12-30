"""Storage controls with a small global and a local solve, plus real limits."""
from pathlib import Path
import math,sys,os,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rank'),str(ROOT/'limitscheck'),str(ROOT/'limits')]
import local as B
from basis import need
from families import twins
from final_panel import panel
from latent import rows,key_el
def form(rs):
    return B.design([key_el(x[:2]) for x in rs],[x[3] for x in rs])
def run():
    z=(0,0,0),(0,)*61
    # Two equal keys of unit mass can total either +32 or -5. Both give
    # residue 32 at p=37. A rank proof alone does not ensure a unique lift.
    def dup(a,b):
        layout=form([(*z,(a,)*64,1),(*z,(b,)*64,1)])
        return layout,[(layout[0][0],2,(a+b,)*64)]
    l,p=dup(16,16);r,q=dup(-2,-3)
    need(l==r and p!=q and B.encode_vec(p[0][2],37)==B.encode_vec(q[0][2],37),'range example')
    codec=B.choose_fast(l);need(codec.p==67,'insufficient width')
    a,b=(codec.store(B.regenerate(d)) for d in (p,q))
    need(a!=b and codec.restore(a)==p and codec.restore(b)==q,'unambiguous')
    # Syntax and length do not authenticate a valid packet from another source.
    need(len(a)==len(b) and codec.restore(a)!=q,'source identity')
    forced=form([(*z,(2,)*64,37)])
    need(B.choose_fast(forced).p==41,'division by zero')
    rs=[(*r,1) for r in rows(1,22121)[:32]]
    cfg=form(rs)
    ref=sorted((key_el(r[:2]),1,r[2]) for r in rs)
    blobs=B.regenerate(ref)
    for enc in (B.choose(cfg),B.choose_fast(cfg)):
        need(enc is not None and enc.restore(enc.store(blobs))==ref,'small basis')
    n=0
    for k in (7,8):
        # Only keys and masses matter for the deficiency test.
        bad=[((j-k//2,0,0),(0,)*61,(1,)*64,math.comb(k,j)) for j in range(k+1)]
        need(B.choose_fast(form(bad)) is None and B.choose(form(bad)) is None,'nonunique constant minor set')
        n+=1
    for g,w,rs,qs in panel():
        need(B.choose_fast(form(rs)) is None,'finite difference grid')
        n+=1
    print(json.dumps(dict(rank_deficient_declines=n,small_cross_check=len(ref),
        two_key_range_example=[32,-5],narrow_width_invalid=True,wide_p=codec.p,divisible_mass_p=41,
        exact_binding_required=True),sort_keys=True))
if __name__=='__main__':run()
