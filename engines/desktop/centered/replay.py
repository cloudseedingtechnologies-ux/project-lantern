"""One offline replay of centered-reader proofs and physical diagnostics. No new draws."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from private_replay import get,main,need,verify,ROOT,files,sha
def clean(x):
    return {k:v for k,v in x.items()if k not in ('cpu_seconds','elapsed_seconds','environment')}
def digest_only(x):return x['byte_identical']
def program(c,full):
    d=c.dir
    near=d/'near'
    pins=c.unpack(True)
    nested={}
    for k in ('row_recheck','bank_trials','transfer_audit','ladder_check'):
        nested[k]=verify(near/k,coverage=False)
    for k in ('CORE','EXPERIMENTS'):
        nested[k]=verify(near/'centered_proof',k+'.sha256',False)
    def parent():
        c.call('base','near/desktop/base/replay.py work/base --quick')
        x=get(d/'work/base/RECEIPT.json')
        need(x['status']=='PASS'and len(x['tests'])==31,'base')
        if full:
            c.call('sign','near/desktop/sign/verify.py near/desktop/base work/sign --full')
            x=get(d/'work/sign/RECEIPT.json')
            need(x['status']=='PASS'and len(x['stages'])==23,'sign')
        for name,args in [('desktop_signs',' near/desktop/base near/desktop/sign'),('desktop_physical',' near/desktop/base')]:
            c.call(name,'near/upstream/'+name+'.py'+args,expect='near/upstream/'+name+'.json')
    def astra():
        for k,cmd,f in [('ticks','signed_ticks.py ../upstream','ticks_v2.json'),
                       ('metadata','inspect_references.py ../desktop/source','references.json'),
                       ('premises','challenge_assumptions.py ../upstream','challenge_receipt.json'),
                       ('policy','audit_transfer.py ../upstream ../desktop','transfer_receipt.json'),
                       ('rows','audit_rows.py ../upstream','row_receipt_v2.json'),
                       ('witnesses','audit_rows.py ../upstream --witnesses','witnesses_v2.json')]:
            if full or k not in ('rows','witnesses'):c.call(k,cmd,'near/row_recheck',f)
    def proof():
        c.call('proof','audit.py result_v1 result_v2 --parents','near/centered_proof','audit.json')
        c.call('transfer','check.py','near/transfer_audit','first.json',clean)
        c.call('matrices','probe.py ../../logs/transfer.out','near/transfer_audit','matrices.json',clean)
        if full:c.call('witness_construction','replay.py','near/centered_proof','replay.json',digest_only)
    def edge():
        c.call('cap_check','check_more.py','near/edge_more','receipt.json')
        if full:
            c.call('cap1','extend.py','near/edge_more','first.json')
            c.call('cap2','extend.py 4194304 12000000 5461','near/edge_more','extra.json')
    def banks():
        if full:c.call('guard','audit.py','near/ladder_check','receipt.json')
        result=json.loads(c.call('banks','check.py'+(' --full' if full else ''),'near/bank_trials'))
        need(result['status']=='PASS' and len(result['replayed'])==(9 if full else 3),'physical')
    c.groups([banks,parent,astra,proof,edge])
    nested['source_integrity']={s:verify(near/s) for s in ('desktop/base','desktop/sign','upstream')}
    if (d/'summarize.py').exists():
        c.call('reports','summarize.py work/newtables')
        t=d/'work/newtables'
        need(files(t)==files(ROOT/'tables') and all((t/k).read_bytes()==(ROOT/'tables'/k).read_bytes() for k in files(t)),'tables')
    return dict(inputs=pins,nested=nested,ticks=get(near/'edge_more/receipt.json')['combined'],
        physical=get(d/'logs/banks.out')['records'])
if __name__=='__main__':main(program)
