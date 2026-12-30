"""Usage: python3 -IBS run_q112.py /path/to/412_Lantern_W142_Carbon_V72_Research_Package.zip
Requires g++ with C++23. Compiles original pinned headers and a private experimental copy.
Inspect the upstream headers before use. No external inputs except this archive and the compiler.
"""
import tempfile,zipfile,hashlib,subprocess,sys,shutil,json
from pathlib import Path
from fractions import Fraction
def run():
    bundle=Path(sys.argv[1])
    if hashlib.sha256(bundle.read_bytes()).hexdigest()!='60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd':
        raise ValueError('W142 archive digest mismatch')
    root=Path(__file__).resolve().parent
    report={}
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        with zipfile.ZipFile(bundle) as z:
            for name in z.namelist():
                if name.endswith('.hpp'):(p/Path(name).name).write_bytes(z.read(name))
        shutil.copyfile(root/'probe.cpp',p/'probe.cpp')
        header=next(p.glob('407*.hpp'))
        for variant in ['original','isolated_change']:
            if variant=='isolated_change':
                old='    rem <<= 1U;\n    if (rem >= den_q112) {\n      rem -= den_q112;\n      quo |= (U128(1ULL) << static_cast<unsigned>(b));\n    }'
                new='    if (rem >= den_q112 - rem) {\n      rem -= den_q112 - rem;\n      quo |= (U128(1ULL) << static_cast<unsigned>(b));\n    } else { rem += rem; }'
                src=header.read_text()
                if src.count(old)!=1:raise ValueError('expected one divider')
                header.write_text(src.replace(old,new))
            variants=[]
            for opt in ['-O0','-O3']:
                subprocess.run(['g++','-std=c++23',opt,'-ffp-contract=off','-fno-fast-math','probe.cpp','-o','probe'],cwd=p,check=True)
                out=subprocess.check_output([str(p/'probe')],cwd=p,text=True)
                variants.append(out)
            if variants[0]!=variants[1]:raise ValueError('compiler disagreement')
            results=report[variant]={'O0_equals_O3':True,'div':[],'tier':[]}
            for line in variants[0].splitlines():
                typ,n,*fields=line.split()
                n=int(n)
                if typ=='div':
                    hi,lo,exact=map(int,fields)
                    q=(hi<<64)+lo
                    correct,rem=divmod(1<<112,n)
                    results[typ].append(dict(n=n,q=q,exact=bool(exact),floor=correct,exact_expected=rem==0,match=(q==correct and bool(exact)==(rem==0))))
                else:
                    ok,cert,h,z,bw,ba=fields
                    err=abs(Fraction(float(z))-1)
                    results[typ].append(dict(n=n,ok=ok=='1',gate=cert=='1',h0=h,z0=z,b_weight=bw,b_arithmetic=ba,
                      within_tau=err*10<=1,false_acceptance=(cert=='1' and err*10>1)))
    print(json.dumps(report,indent=2))
if __name__=='__main__':run()
