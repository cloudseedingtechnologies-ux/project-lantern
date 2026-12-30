"""Run the unmodified bank on both fixtures and verify record and interval claims."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert os.sched_getaffinity(0)=={1}
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SOURCES={
    'codec_review/boundary.py':'0b78f41fbea5e36a292428f6341703b03cb67c151849d0480097d810dcb38b19',
    'rays/bank.py':'fa617d7433483abf1e7fa76be28784d79a3da4dd8f8cfffab98780325d1e7b35',
    'rays/extension.py':'69594fb7453f4f8fdc413aab0f6845dbb6fd7f76e2656e254c5649dd6be006c3',
    'rays/kernel.py':'02d1cf6370db880b10f86d0787f2a703607ab33e012ca14f3a2f360519e942c4',
}
ROM='81c7fb756628c963ddadc347b6785808805864e37f04e2fc0b6eb13631cde395'


def digest(b):
    return sha256(b).hexdigest()


for path,h in SOURCES.items():
    assert digest((ROOT/path).read_bytes())==h,path
sys.path[:0]=[str(ROOT),str(HERE)]
from rays import bank
import prove
import make_pair
assert Path(bank.__file__).resolve()==ROOT/'rays'/'bank.py'
assert Path(prove.__file__).resolve()==HERE/'prove.py'


def inside_box(trace,proof):
    # The trace has 2^344-scaled intervals for D and the four signed sums.
    q=1<<proof['precision']
    scale=trace['scale']
    assert scale==1<<344
    dl,dh,nl,nh=proof['exact_integer_enclosure_Q']
    assert len(trace['box'])==5
    for (lo,hi),(v,w) in zip(trace['box'],[(dl,dh)]+[(nl,nh)]*4):
        assert lo*q <= v*scale <= w*scale <= hi*q


def main():
    proof=prove.report()
    assert proof==json.loads((HERE/'proof.json').read_text())
    buf=bank.make()
    assert digest(buf)==ROM
    q=(1,0)
    records=[]
    trees=[]
    events=[]
    meta=[]
    report=dict(query=q,source_sha256=SOURCES,rom_sha256=ROM)
    for label,rows in zip(prove.LABELS,make_pair.fixture()):
        raw=(HERE/(label+'.bin')).read_bytes()
        assert raw==bank.reader.pack(rows)==make_pair.encode(rows)
        assert rows==prove.read(label)
        tree,k=bank.build(raw,buf)
        assert len(tree)==15872 and tree[0]==3
        assert k['keys']==1757 and k['active']==1636
        assert k['candidates']==k['stored']==tree[72]==1
        assert tree[73]==16 and bank.TABLE[tree[73]]==q
        assert not (int.from_bytes(tree[4:24],'little')>>16)&1
        assert bank.tick(16,0)==q and k['entries']==32
        event=bank.read(tree,buf,q)
        assert event['redirect']==0 and event['attempts']==1 and event['visits']==[1,16]
        assert event['status']==event['outcome']=='HOLD' and event['reason']=='box'
        assert event['denied'] is None and event['credits']==659
        assert event['negative']==dict(nonzero=True,tiny=False,impossible=False,cost=659)
        tr,=event['trace']
        assert tr['action']=='bank' and not tr['ok'] and tr['words']==(1,1,1,1)
        for m in ('pade','taylor'):
            inside_box(tr,proof[label][m])
        start=7680+64*event['redirect']
        record=tree[start:start+64]
        d,w,p=bank.decode(record)
        assert d==proof[label]['pade']['mass_floor_Q83']
        assert len(set(w))==1 and p==130
        records.append(record)
        trees.append(tree)
        events.append(event)
        meta.append(k)
        report[label]=dict(raw_sha256=digest(raw),tree_sha256=digest(tree),
                           best_relative_error_minus_0_1_approx=proof[label]['pade']['relative_error_minus_tenth_approx'],
                           mathematically_feasible=proof[label]['pade']['feasible'])
    assert records[0]==records[1] and len(records[0])==64
    assert meta[0]==meta[1] and events[0]==events[1]
    diff=[i for i,(a,b) in enumerate(zip(*trees)) if a!=b]
    assert diff[0]==7808 and len(diff)==128
    assert trees[0][:7680]==trees[1][:7680] and trees[0][9728:]==trees[1][9728:]
    report.update(build=meta[0],event=events[0],record_offset=7680,
                  record_hex=records[0].hex(),record_sha256=digest(records[0]),
                  decoded_D_W_shift=bank.decode(records[0]),first_distinct_byte=diff[0],
                  differing_bytes=len(diff),exact_truth_inside_bank_boxes=True)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
