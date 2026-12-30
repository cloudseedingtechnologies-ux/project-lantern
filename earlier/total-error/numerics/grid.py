"""Integer-only cross-check and sharpenings of Desktop's scalar test.
W=sum(w), P=sum(w*m), G=sum(w*m*v). Exact h=H/(256P), ideal b=G/P.
All weights are positive. This is a finite census, not statistical inference."""
from itertools import product
from collections import Counter
import json
def need(ok,where):
    if not ok:raise ArithmeticError(where)
def gate(n,d,room,scale):
    return n*scale <= d*room
def sharp(D,M,m,room,scale):
    # D * (sqrt(M)-sqrt(m))/(sqrt(M)+sqrt(m)) <= room/scale.
    if room<0:return False
    a=D*scale
    return room>=a or M*(a-room)**2 <= m*(a+room)**2
def main():
    counts=Counter()
    by={}
    examples={}
    for row in product(product((1,2,5),(-1,0,2),(100,101,105)),repeat=3):
        w,v,c=zip(*row)
        W=sum(w);P=sum(a*b for a,b in zip(w,c))
        B=sum(a*b for a,b in zip(w,v));G=sum(a*b*d for a,b,d in row)
        D=max(v)-min(v);M=max(c);m=min(c)
        variation=sum(a*abs(W*d-P) for a,d in zip(w,c))
        bounds={'Desktop':(D*(M-m),4*m), 'rational':(D*(M-m),M+3*m),
                'D_times_TV':(D*variation,2*W*P),'oracle_shift':(abs(G*W-B*P),W*P)}
        for n,d in bounds.values():need(n*W*P>=abs(G*W-B*P)*d,'bound')
        for r in (0,1,32):
            H=256*G+r*P
            good=10*abs(W*H-256*P*B)<=abs(256*P*B)
            counts['total']+=1;counts['within']+=good
            # Shift only S=|b-y| upper bound. h-centred gate charges |r/256| separately.
            # b-centred gate: |99 b-100h|+99 S <=10|h|.
            rooms={'h':(abs(H)-11*r*P,11*256*P),
                   'b':(10*abs(H)-abs(99*256*G-100*H),99*256*P)}
            decisions={}
            for centre,(room,scale) in rooms.items():
                for name,(n,d) in bounds.items():
                    decisions[centre+'_'+name]=gate(n,d,room,scale)
                decisions[centre+'_sharp']=sharp(D,M,m,room,scale)
            for name,ok in decisions.items():
                need(not ok or good,'false acceptance '+name)
                state=by.setdefault(name,Counter())
                state['accepted']+=ok;state['false_pass']+=int(ok and not good)
                state['valid_held']+=int(good and not ok)
                if ok and not decisions['h_Desktop'] and name not in examples:
                    examples[name]={'rows_w_v_factor100':row,'residual_numerator_over_256':r,
                                    'target':[B,W],'returned':[H,256*P]}
            n,d=bounds['Desktop']
            counts['unsafe_omitting_rho']+=int(not good and gate(n,d,abs(H),11*256*P))
            for c0 in ('h_','b_'):
                chain=[decisions[c0+k] for k in ('Desktop','rational','sharp','D_times_TV','oracle_shift')]
                need(chain==sorted(chain),'monotonicity')
            for k in (*bounds,'sharp'):
                need(not decisions['h_'+k] or decisions['b_'+k],'centering')
    need((counts['total'],counts['within'],by['h_Desktop']['accepted'],counts['unsafe_omitting_rho'])==(59049,39681,34041,14211),'prior record')
    return dict(counts=counts,gates=by,first_additional_pass=examples)
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
