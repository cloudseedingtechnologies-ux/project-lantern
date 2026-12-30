"""Single-tail exclusion via a dyadic ln(2) interval. Pure Python, integer/rational only.
A PASS from this routine means no feasible vector. An inconclusive bracket must
continue to the usual numerical test. Never use a zero witness for nonzero truth.
"""
import csv,io,struct,sys,json,hashlib,zipfile
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
def need(test,name):
    if not test: raise ValueError(name)
def p(e):return F(2)**e
def bf(b):
    a=(b>>7)&255
    need(a!=255,'finite')
    return (-1 if b>>15 else 1)*((b&127)+(128 if a else 0))*p(max(1,a)-134)
# ln 2 = 2 atanh(1/3). Bound the positive remaining series by a geometric series.
M=1<<15;A=22713;B=22714
S=sum(F(2,(2*i+1)*3**(2*i+1)) for i in range(7))
U=S+F(2,15*3**15)*F(9,8)
need(A < S*M < U*M < B,'log bracket')
def bracket(g,amp,minexp):
    # 131 equal maxima with V=0. One nonzero tail on one axis.
    # For r=g-k ln 2 >= 0 use 1-r <= exp(-r) <= 1/(1+r).
    need(g>=0 and amp>0,'domain')
    q=g*M;k=q//B
    a=(q-k*B)/M;b=(q-k*A)/M
    need(0<=a<=b,'reduction')
    scale=amp*p(-k-minexp)
    # 131 < D <=132. The magnitude is in positive units of the smallest step.
    low=scale*max(F(0),1-b)/132
    high=scale/(131*(1+a))
    left=low*F(9,10);right=high*F(11,10)
    first=max(1,-(-left//1));last=right//1
    return first>last,(k,a,b,low,high,left,right,first,last)
def main(src,controls):
    d=src.read_bytes()
    need(hashlib.sha256(d).hexdigest()=='1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a','inputs')
    data=zipfile.ZipFile(io.BytesIO(d)).read('payload/inputs.dat')
    oracle=list(csv.DictReader(controls.open()))
    index={(int(r['index']),r['mode']):r for r in oracle}
    need(len(index)==len(oracle)==1854,'reference count')
    by=Counter();todo=[];example=None
    for i in range(618):
        buf=data[4+33920*i:4+33920*(i+1)]
        w=struct.unpack('<16960H',buf)
        nz=[(t//64,t%64,abs(bf(u))) for t,u in enumerate(w[133*64:]) if u&32767]
        if len(nz)!=1:continue
        token,col,amp=nz[0]
        Q=[(j,bf(x)) for j,x in enumerate(w[:64]) if x&32767]
        dots=[sum(v*bf(w[(j+1)*64+t]) for t,v in Q) for j in range(132)]
        g=max(dots)-dots[token]
        need(g>0 and dots.count(max(dots))==131,'single active tail geometry')
        for mode,e in [('FP64',-1074),('FP32',-149),('BF16',-133)]:
            rejected,detail=bracket(g,amp,e)
            r=index[i,mode]
            need(r['stored_sha256']==hashlib.sha256(buf).hexdigest() and r['kind']=='tail','binding')
            low,high=detail[3:5]
            need(low*p(e)<=F(r['lower_magnitude'])<=F(r['upper_magnitude'])<=high*p(e),'independent enclosure')
            need(rejected==(r['offline_outcome']=='EXCLUDED'),'guard vs narrow calculation')
            by[mode+('_excluded' if rejected else '_continue')]+=1
            if rejected and r['early_exclusion']=='0':
                need(g==712 and amp==p(-38) and e==-1074,'last 12')
                todo.append(i)
                example={k:str(x) for k,x in zip(('k','r_lo','r_hi','lo','hi','band_lo','band_hi','first','last'),detail)}
    need(len(todo)==12 and sum(by.values())==648 and by['FP64_continue']==168 and
        by['FP64_excluded']==48 and by['FP32_excluded']==by['BF16_excluded']==216,'totals')
    # An exactly integral endpoint is admissible. Test inclusive inequalities.
    need(F(example['band_lo'])>3 and F(example['band_hi'])<4,'empty integer band')
    print(json.dumps(dict(scope='One setting per fixture and format, independent of fallback. Offline only.',
          ln2_scaled=[A,B,M],result=by,new_exclusions_vs_first_guard=todo,fp64_gap712_amp_2m38_units=example,
          positive_tail_settings=648,unrepresentable_per_switch=480,unresolved_refinements_if_all_witnesses_fast=0,
          implementation='Keep scale as an exponent. Skip decisions require exact structure or rigorous equivalent bounds.'),
          sort_keys=True,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
