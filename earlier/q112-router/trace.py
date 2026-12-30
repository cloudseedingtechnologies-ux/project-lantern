"""Additional mechanistic evidence only. Compare raw output against untouched original for every trace."""
import sys,tempfile,subprocess,collections,json
from pathlib import Path
from cases import wire,freeze,sha,need
from variants import ROOT,sources,replace,compile_at
from extra import inputs
TAGS=['01_plain','02_null_key','04_pair','06_edge','07_edge','14_lowmass','16_wrapped']
MARK='    const U128 w_mid_q ='
LOG=r'''    auto dump128 = [](U128 v) {
      std::fprintf(stderr, " %016llx%016llx", (unsigned long long)(v>>64), (unsigned long long)v);
    };
    if (t==0) {
      std::fprintf(stderr,"head %d",T);
      dump128(sum_lo); dump128(sum_hi); std::fprintf(stderr,"\n");
    }
    if (t==0 || e_lo[t]!=e_lo[t-1] || e_hi[t]!=e_hi[t-1]) {
      std::fprintf(stderr,"term %d",t);
      dump128(e_lo[t]); dump128(e_hi[t]); dump128(w_lo_q); dump128(w_hi_q);
      std::fprintf(stderr,"\n");
    }
'''
def explain(lines):
    result=[]
    for line in lines.splitlines():
        typ,n,*words=line.split()
        x=[int(b,16) for b in words]
        if typ=='head':
            result.append(dict(T=int(n),accumulator=x,runs=[]))
        else:
            need(typ=='term','trace')
            result[-1]['runs'].append(dict(start=int(n),exp_q=x[:2],observed_q=x[2:]))
    s=1<<112
    for r in result:
        terms=r['runs']
        for i,a in enumerate(terms):
            a['count']=(terms[i+1]['start'] if i+1<len(terms) else r['T'])-a['start']
        sums=[sum(a['count']*a['exp_q'][j] for a in terms) for j in (0,1)]
        r['unbounded_sum']=sums
        r['overflow_in_sum']=sums[1]>=1<<128
        r['mass_approx']=sums[1]/s
        need(r['accumulator']==[max(s,sums[0]%(1<<128)),sums[1]%(1<<128)],'accumulator compared with bigint')
        for a in terms:
            lo,hi=a['exp_q']
            a['expected_q']=[lo*s//sums[1],-(-hi*s//sums[0])]
            a['q_match']=a['expected_q']==a['observed_q']
    return result
def main():
    data={}
    with tempfile.TemporaryDirectory() as td:
        d=sources(Path(td)/'trace','original')
        header=next(d.glob('407*.hpp'))
        header.write_text('#include <cstdio>\n'+replace(header.read_text(),MARK,LOG+MARK))
        exe=compile_at(d,'3')
        for tag in TAGS+['extra_32804_9','extra_32804_10']:
            if tag in TAGS:
                raw=wire(freeze()[tag])
                ref=ROOT/'observed/original'/(tag+'.bin')
            else:
                raw=inputs(32804,256,int(tag.split('_')[-1]))
                ref=ROOT/'extra/original'/(tag+'.bin')
            a=d/'in';b=d/'out'
            a.write_bytes(raw)
            run=subprocess.run([str(exe),'--eval-batch-v72',str(a),str(b)],check=True,capture_output=True,text=True)
            need(b.read_bytes()==ref.read_bytes(),'tracing altered delivery')
            data[tag]=dict(same_as_original=True,output_sha256=sha(b.read_bytes()),stderr=run.stderr,tier1b=explain(run.stderr))
    return data
if __name__=='__main__':print(json.dumps(main(),indent=2))
