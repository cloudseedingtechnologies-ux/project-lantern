"""Regression and one-change control for the reported #397 bound clamp. CPU only."""
import argparse
import csv
from decimal import Decimal as D, localcontext
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parent
HEADER=ROOT/'carbon397.hpp'
PIN='80be5ba20b96c94893e75bad2e6c359c9b72a6a3ec6dc970195ff2143eb60c3a'
CLAMP='const double b_clamped = (bh > 2048.0) ? 2048.0 : bh;'
GUARD='if (!(bh <= 2048.0)) { all_certified = false; break; }\n      const double b_clamped = bh;'
def require(ok,detail):
    if not ok:
        raise ValueError(detail)
def test(out):
    require(hashlib.sha256(HEADER.read_bytes()).hexdigest()==PIN,'Unexpected Carbon #397 bytes')
    raw=HEADER.read_text()
    require(raw.count(CLAMP)==1,'unexpected expression')
    out.mkdir(exist_ok=False)
    with localcontext() as ctx:
        ctx.prec=85
        # Four high tokens with logit 16. The other 512 tokens have logit zero.
        # All 64 output coordinates agree, so this is also the vector relative L2 error.
        ref=D(262144)/(1+D(128)*D(-16).exp())
        print('Analytic unrounded value per coordinate',ref)
        for label,src in [('stock',raw),('reject_clipped',raw.replace(CLAMP,GUARD))]:
            outputs=[]
            with tempfile.TemporaryDirectory() as d:
                wd=Path(d)
                (wd/'carbon397.hpp').write_text(src)
                (wd/'check.cpp').write_bytes((ROOT/'check.cpp').read_bytes())
                for opt in ('-O0','-O3'):
                    subprocess.run(['g++','-std=c++23','-Wall','-Wextra','-Werror','-ffp-contract=off',opt,
                                    'check.cpp','-o','probe'],cwd=wd,check=True,timeout=120)
                    data=subprocess.check_output([str(wd/'probe')],cwd=wd,timeout=30,text=True)
                    outputs.append(data)
                    rows=list(csv.DictReader(io.StringIO(data)))
                    require(len(rows)==12,'wrong row count')
                    require({(row['tau'],int(row['policy'])) for row in rows}==
                            {(t,p) for t in ('0.10','0.15') for p in (3,6,7,8,10,11)},'wrong cases')
                    failures=[]
                    for row in rows:
                        y=D.from_float(float(row['y_component']))
                        rel=abs(y-ref)/ref
                        row['relative_error']=format(rel,'.18g')
                        t=D(row['tau'])
                        p=int(row['policy'])
                        if rel>t:
                            failures.append((str(t),p))
                        bad=label=='stock' and t==D('0.15') and p in (6,7,8,11)
                        require((rel>t)==bad and row['ok']=='1','unexpected disposition')
                        if bad:
                            require(row['final']=='0-0-0-0' and D(row['b_hi'])>2048 and row['extra']=='0','wrong failing state')
                        else:
                            require(row['final']=='4-4-4-4' and rel<D('1e-10'),'unexpected control result')
                    print(label,opt,'violations in accepted results',failures)
                require(outputs[0]==outputs[1],label+' output differed by optimization level')
                with (out/(label+'.csv')).open('w',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
                    w.writeheader()
                    w.writerows(rows)
                expected=ROOT/'observed'/(label+'.csv')
                if expected.is_file():
                    print(label,'byte match to recorded CSV',expected.read_bytes()==(out/(label+'.csv')).read_bytes())
    print('Reproduction matched the expected original discrepancy and diagnostic control.')
    print('No Unified V70 code is called here.')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output_directory',type=Path,help='New directory for comparison CSVs')
    test(ap.parse_args().output_directory)
