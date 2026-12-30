"""Small proofs, input constraints, deliberate errors and receiver dry run."""
import io,json,sys,tempfile,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import solver,verify,receive_v12 as recv
from independent import oracle_test
from solver import need
def rejected(f,*args):
    try:f(*args)
    except ValueError:return
    raise RuntimeError('invalid input accepted')
def run():
    x=dict(id='small',a=1,v0=[0],u=[[1]],c=[0])
    stream=io.BytesIO()
    r=solver.solve(x,write=stream.write); tree=stream.getvalue()
    need(r['verdict']=='PASS' and r['maximum']==0)
    verify.verify(x,r,io.BytesIO(tree))
    for b in (tree+b'!',tree[:-1],b'\xff',b'\x00',b'\x41\x41'):
        rejected(verify.verify,x,r,io.BytesIO(b))
    for rec in ({'verdict':'FAIL'},{'maximum':1},{'complete':False},{'bits':2},
                {'input_sha256':'0'*64},{'nodes':42},{'tail':8}):
        rejected(verify.verify,x,r|rec,io.BytesIO(tree))
    rejected(verify.verify,x|{'a':2},r,io.BytesIO(tree))
    for change in ({'a':True},{'a':1.0},{'c':[False]},{'c':[1.5]},{'v0':[0,1]},
                   {'a':float('inf')},{'c':[]},{'u':[[0]]*17,'c':[0]*17}):
        rejected(solver.solve,x|change)
    rejected(solver.load,'{"id":"a","id":"b","v0":[0],"a":0,"c":[0],"u":[[0]]}')
    need(solver.solve(x|{'a':2},0)['verdict']=='HOLD')
    need(solver.solve(x|{'a':0},0)['verdict']=='FAIL')
    g=solver.solve(x|{'a':0,'c':[1],'u':[[0]]})
    need(g['guard']==-1 and g['maximum']==-1 and g['verdict']=='FAIL')
    big=2**100
    need(solver.solve(x|{'a':big,'u':[[big]]})['maximum']==0)
    # A mock row layout checks the receiver only. No private CSV or ZIP needed.
    with tempfile.TemporaryDirectory() as td:
        dst=Path(td); rows=[['row']]+[[str(i)] for i in range(1,241)]
        xs=[x|dict(id='mock%d'%i,a=int(i<160)) for i in range(240)]
        labs=[dict(id=q['id'],row=i+1,original_fields=rows[i+1],safe=i<160,accepted256=i<154) for i,q in enumerate(xs)]
        recv.inventory(rows,xs,labs)
        rejected(recv.inventory,rows,xs,labs[:-1])
        rejected(recv.inventory,rows,xs,[labs[0]|{'original_fields':['000']}]+labs[1:])
        rejected(recv.inventory,rows,xs,labs[::-1])
        rejected(recv.inventory,rows,xs,[labs[0]|{'accepted256':False}]+labs[1:])
        rejected(recv.get_csv,Path(__file__))
        summary=recv.calculate(xs,labs,dst)
        need(summary['matches']==summary['coordinate_matches']==240 and len(summary['six'])==6 and summary['peak']==1)
        with (dst/'comparison.csv').open() as stream:need(len(list(csv.reader(stream)))==241)
    print('PASS: malformed inputs, proof changes, zero budget, guard and synthetic receiver checks.')
    oracle_test.run()
if __name__=='__main__':run()
