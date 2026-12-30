"""Extract four real-pass BF16-fail head states, or verify them without NumPy."""
import json,sys
from pathlib import Path
from fractions import Fraction as F
from joint import solve_joint
from intersection import accepts, violation
from geometry import S,nearest
from struct import pack,unpack

def extract(src):
    import precision
    store=[]
    f=precision.trial
    def snapshot(*args):
        store.append(args)
        return f(*args)
    precision.trial=snapshot
    try:
        jobs=[]
        for i,row in enumerate(precision.collect(src)):
            if row['ball_real'] and not row['joint']:
                c,r,R,p=store[i]
                jobs.append({'state':row,'unit':'2^-133','center':c,'caps':r,'R':R,'pct':p})
        print(json.dumps(jobs,indent=1,sort_keys=True))
    finally:precision.trial=f
def verify(src):
    a=json.loads(src.read_text())
    if len(a)!=4:raise ArithmeticError('state count')
    for obj in a:
        row=obj['state']
        c,r=([F(x,S) for x in obj[k]] for k in ('center','caps'))
        R=F(obj['R'],S);t=F(obj['pct'],100)
        if R*R>t*t*sum(x*x for x in c):raise ArithmeticError("real")
        j=solve_joint(c,r,R,t)
        if j.feasible:raise ArithmeticError("BF16 unexpectedly feasible")
        for code,bits in (('e',16),('f',32)):
            # Native binary64 to binary16/32 casts for an independent point check.
            z=[F(unpack('<'+code,pack('<'+code,float((1-t*t)*x)))[0]) for x in c]
            if not accepts(violation(c,[R]*64,R,t,z)):raise ArithmeticError('native cast')
            back=[F(nearest(x.numerator*S,x.denominator),S) for x in z]
            if accepts(violation(c,r,R,t,back)):raise ArithmeticError('recast')
        print(row['label'],row['head'],row['levels'],obj['pct'],j.candidates,'BF16 fails, FP16 and FP32 pass, BF16 recasts fail')
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--extract':extract(Path(sys.argv[2]))
    else:verify(Path('boundary.json'))
