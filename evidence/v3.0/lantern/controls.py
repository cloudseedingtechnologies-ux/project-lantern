"""Distinguish envelope, syntax, semantic and completeness checks."""
from pathlib import Path
import json,runpy
P=runpy.run_path(str(Path(__file__).with_name('panel.py')))
W,Q,S,O,need=(P[k]for k in ('wire','Q','second','oracle','need'))
def rejected(f,*args):
    try:f(*args)
    except ValueError as e:return str(e)
    raise ValueError('expected rejection in '+f.__name__)
def run():
    items={}
    for study,tag,name,u,b,rr in P['join']():
        if name in ('refill00','refill01','null-00')and tag in ('Four','null'):items[name]=(u,b,rr)
    a,ra,A=items['refill00']; c,rc,C=items['refill01']; n,rn,N=items['null-00']
    j=Q.index(-1)
    need(A[j][0]=='YES' and C[j][0]=='IMPOSSIBLE' and A[j][1]==C[j][1],'opposite pair')
    s=W['encode'](C,c); read=W['read']
    err={'wrong_source':rejected(read,s,a),'omitted':rejected(read,s[:-1],c),
        'changed':rejected(read,s[:-1]+bytes([s[-1]^1]),c),
        'bad_mode':rejected(read,W['frame'](9,s[40:-32],c),c),
        'bad_size':rejected(read,W['frame'](2,b'0'*239,c),c),
        'bad_padding':rejected(read,W['frame'](3,s[40:-32]+b'\0',c),c),
        'bad_query':rejected(W['answer'],C,0)}
    def alter(label,uid,b,rows,k,rep):
        R=rows[:];R[k]=rep
        pkt=W['encode'](R,uid)
        need(read(pkt,uid)==R,'must be syntactically good')
        err[label+'_admission']=rejected(W['admit'],pkt,uid,rows)
        err[label+'_arithmetic']=rejected(S['check'],S['groups'](b),Q[k],rep)
    alter('false_YES',c,rc,C,j,A[j])
    alter('false_IMPOSSIBLE',a,ra,A,j,C[j])
    alter('negative_exact_zero',n,rn,N,0,('YES',(32768,0,0,0)))
    D=A[:];D[0],D[1]=D[1],D[0]
    swapped=W['encode'](D,a)
    need(read(swapped,a)==D,'swap')
    err['swap']=rejected(W['admit'],swapped,a,A)
    err['swap_arithmetic']=rejected(S['check'],S['groups'](ra),Q[0],D[0])
    D=A[:];D[j]=('HOLD',None)
    pkt=W['encode'](D,a)
    need(len(pkt)==312 and pkt[5]==2 and read(pkt,a)==D,'hold packet')
    need(W['answer'](read(pkt,a),-1)==('HOLD',None),'hold')
    err['lost_YES']=rejected(W['admit'],pkt,a,A)
    need(W['answer'](C,-1)==('IMPOSSIBLE',None),'no release on negative')
    need(W['answer'](A,-1)==A[j],'positive')
    tests=runpy.run_path(str(P['R']/'audit/test60.py'))
    count=tests['oracle_controls'](O['decide'])
    return dict(opposite={'inputs':[a,c],'query':-1,'words':['%04x'%i for i in A[j][1]]},rejections=err,
                rejection_checks=len(err),oracle_controls=count,hold_layout='PASS',non_delivery='PASS')
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
