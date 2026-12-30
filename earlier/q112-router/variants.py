"""Source-controlled comparisons on fresh copies. All modifications are diagnostic."""
import json,zipfile,difflib,subprocess,sys
from pathlib import Path
from cases import PIN,sha,need
ROOT=Path(__file__).resolve().parent
def replace(s,a,b):
    need(s.count(a)==1,'header mismatch '+a[:40])
    return s.replace(a,b)
def variant(s,which):
    if which=='original':return s
    if which=='divider':
        return replace(s,'''    rem <<= 1U;
    if (rem >= den_q112) {
      rem -= den_q112;
      quo |= (U128(1ULL) << static_cast<unsigned>(b));
    }''','''    if (rem >= den_q112 - rem) {
      rem -= den_q112 - rem;
      quo |= (U128(1ULL) << static_cast<unsigned>(b));
    } else { rem += rem; }''')
    if which=='guard':
        old='    sum_lo += e_lo[static_cast<size_t>(t)];'
        return replace(s,old,'''    const U128 safe_max = U128(1) << 127;
    const size_t row_ix = static_cast<size_t>(t);
    if (e_lo[row_ix] > e_hi[row_ix] || e_hi[row_ix] > kOneQ112 ||
        e_hi[row_ix] > safe_max - sum_hi) return false;
'''+old)
    need(which=='wide','unknown build')
    # Replace the old helper only. The budget, original exponential, router and CLI are unchanged.
    begin=s.index('// Divides (num_q112')
    end=s.index('// Full Tier-1B',begin)
    s=s[:begin]+(ROOT/'changes/wide.inc').read_text()+'\n'+s[end:]
    s=replace(s,'  U128 sum_lo = 0U, sum_hi = 0U;', '  Q112Sum sum_lo{}, sum_hi{};')
    s=replace(s,'''    sum_lo += e_lo[static_cast<size_t>(t)];
    sum_hi += e_hi[static_cast<size_t>(t)];
  }
  if (sum_lo < kOneQ112) sum_lo = kOneQ112;''','''    const size_t row_ix = static_cast<size_t>(t);
    if (e_lo[row_ix] > e_hi[row_ix] || !sum_lo.add_exp(e_lo[row_ix]) ||
        !sum_hi.add_exp(e_hi[row_ix])) return false;
  }
  if (sum_lo.below(Q112Sum{kOneQ112,0}) || sum_hi.below(sum_lo)) return false;''')
    s=replace(s,'''    const U128 w_lo_q = div_q112_ratio_floor_v72(e_lo[static_cast<size_t>(t)], sum_hi, ex_lo);
    const U128 w_hi_q = div_q112_ratio_floor_v72(e_hi[static_cast<size_t>(t)], sum_lo, ex_hi) + (ex_hi ? 0U : 1U);''','''    U128 w_lo_q=0, w_hi_q=0;
    if (!q112_div_checked(e_lo[static_cast<size_t>(t)],sum_hi,w_lo_q,ex_lo) ||
        !q112_div_checked(e_hi[static_cast<size_t>(t)],sum_lo,w_hi_q,ex_hi)) return false;
    if (!ex_hi) ++w_hi_q;
    if (w_lo_q > w_hi_q || w_hi_q > kOneQ112) return false;''')
    return s
def sources(folder,which):
    src=next((ROOT/'upstream').glob('412*.zip'))
    need(sha(src.read_bytes())==PIN,'carbon digest')
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(src) as z:
        need(len(z.namelist())==len(set(z.namelist()))==11 and z.testzip() is None,'original ZIP')
        mf=next(n for n in z.namelist() if n.endswith('/SHA256SUMS'))
        sums={mf.rsplit('/',1)[0]+'/'+name.lstrip('*'):v for v,name in
              (line.split(maxsplit=1) for line in z.read(mf).decode().splitlines())}
        need(set(sums)==set(z.namelist())-{mf} and all(sha(z.read(k))==v for k,v in sums.items()),'upstream inventory')
        for k in sums:
            if k.endswith(('.cpp','.hpp')):(folder/Path(k).name).write_bytes(z.read(k))
    h=next(folder.glob('407*'))
    orig=h.read_text()
    if which!='original':
        changed=variant(orig,which)
        h.write_text(changed)
        delta=''.join(difflib.unified_diff(orig.splitlines(keepends=True),changed.splitlines(keepends=True),fromfile='a/'+h.name,tofile='b/'+h.name))
        (folder/(which+'.diff')).write_text(delta)
    return folder
def compile_at(folder,opt,haswell=False):
    folder=Path(folder).resolve()
    flags=['g++','-std=c++23','-O'+opt]+(['-march=haswell'] if haswell else [])+['-ffp-contract=off','-Wall','-Wextra','-Werror','-I.']
    cmd=flags+[next(folder.glob('408*.cpp')).name,'-o','driver']
    subprocess.run(cmd,cwd=folder,check=True)
    ids={a.name:sha(a.read_bytes()) for a in sorted(folder.iterdir()) if a.suffix in ('.cpp','.hpp') or a.name=='driver'}
    (folder/'build.json').write_text(json.dumps(dict(argv=cmd,inputs_and_driver=ids,compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0]),indent=2)+'\n')
    return folder/'driver'
