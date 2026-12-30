"""Read the records from disk, join against original inputs, and show a decision.
Examples in README.md. Use trusted local extracts after verifying the inventory.
"""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,csv
R=Path(__file__).resolve().parent
def need(x,why):
    if not x:raise ValueError(why)
def lantern(panel,name,q):
    q=int(q)
    p=runpy.run_path(str(R/'lantern/panel.py'));w=p['wire'];s=p['second'];o=p['oracle']
    i=p['Q'].index(q)
    with (R/'results/packets.csv').open()as f: hit,=[r for r in csv.DictReader(f)if (r['tag'],r['name'])==(panel,name)]
    u=hit['raw']
    with (R/'results/adaptive.bin').open('rb')as f:
        f.seek(int(hit['offset']));packet=f.read(int(hit['adaptive']))
    need(sha256(packet).hexdigest()==hit['packet'],'frame')
    study,tag,n,uid,b,ref=next(t for t in p['join']()if t[3]==u)
    need((tag,n,study)==(panel,name,hit['study']),'identity')
    rows=w['admit'](packet,uid,ref)
    ver,a=rows[i]
    proof=o['decide'](b,q)
    nearest=' '.join('%04x'%k for k in a)if a else ''
    need((ver,nearest)==(proof['verdict'],proof['words']) and s['check'](s['groups'](b),q,rows[i])==ver,'raw replay')
    ans=w['answer'](rows,q)[1]
    return dict(panel=tag,name=n,raw=uid,query=q,decision=ver,nearest_for_audit=nearest,delivery=nearest if ans else None,
        margin_bounds=[proof['margin_lo'],proof['margin_hi']],contract='100 times squared error <= squared norm')
def atlas(dataset,cell,shot):
    d=runpy.run_path(str(R/'qforge/run.py'));c=d['C']
    source,uid=d['load'](R/'in/atlas',213,'87287a940d53d02da33e985da144a33ea583a391736cd77e07ab19aae0dd0020')
    meta,rows,keys=d['parse'](dataset,source['datasets'][dataset],uid)
    i=keys.index((cell,int(shot)))
    f=(R/'qforge/packets'/(dataset+'.full.qf')).read_bytes()
    recovered=c.decode(f,meta,c.tag(meta,c.dense(rows,False),False))
    need(rows==recovered,'source agreement')
    v=recovered[i]
    return dict(cohort=dataset,source=uid.hex(),cell=cell,shot=int(shot),truth=v[0],fired_flags=v[1],recorded_cert_flag=v[2],
        predicted=dict(zip(c.ARMS,v[3:])),mistakes=[k for k,x in zip(c.ARMS,v[3:])if x!=v[0]])
def main(args):
    if not args:
        return [lantern('Four',n,-1)for n in ('refill00','refill01')]+[atlas('fresh_w108_heldout_2560','dualkonig_cat36_mirror292_X_seed208402',137)]
    return {'lantern':lantern,'qforge':atlas}[args[0]](*args[1:])
if __name__=='__main__':print(json.dumps(main(sys.argv[1:]),indent=2))
