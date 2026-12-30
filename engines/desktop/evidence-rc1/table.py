"""Build the local, self-contained table. Decimal numbers here are display labels only."""
import csv,io,json
from decimal import Decimal,localcontext
from fractions import Fraction as F
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import dump,need
def build(blob):
    cases=[];dec={};text={};values=[]
    def intern(s):
        if s not in text:
            text[s]=len(values)
            values.append(s)
        return text[s]
    def short(s):
        if s=='NA':return '—'
        if s not in dec:
            x=F(s)
            with localcontext() as ctx:
                ctx.prec=12
                d=Decimal(x.numerator)/Decimal(x.denominator)
                dec[s]=str(d.normalize()) if d==d.to_integral() and abs(d)<1000 else format(d,'.7g').replace('E','e')
        return dec[s]
    for r in csv.DictReader(io.StringIO(blob.decode('ascii'))):
        i=int(r['index'])
        if i==len(cases):
            ismax=r['family']=='max'
            if ismax:
                s='2²⁶' if r['S']!='0' else '0'
                d='0' if r['d_exp']=='0' else '2^'+r['d_exp']
                desc=f"m={r['m']}  b={r['b']}  S={s}  d={d}  v={r['v']}"
            else:
                g={'712/1':'712','90719/128':'708 + 190/256','181439/256':'708 + 191/256'}[r['gap']]
                desc=f"g={g}  A={short(r['amplitude'])}"
            target=short(r['target_lo']) if r['target_kind']=='point' else (
                    ('just below 1' if r['signed']=='0' else 'just above −1') if ismax else '≈ '+short(r['target_lo']))
            cases.append(dict(id=i,family=r['family'],name=r['fixture'],params=desc,layout=r['layout'],
                signed=int(r['signed']),axis=int(r['axis']),target=target,low=intern(r['target_lo']),high=intern(r['target_hi']),
                kind=r['target_kind'],rows=[]))
        entry={k:r[k] for k in ('mode','route','accuracy','proxy','w_contains','w_order','w_sum_all_orders',
            'w_normalization_feasible','fixture_evidence','attainable','link2','link4','box_03','format','key','proof_source')}
        entry.update(fb=int(r['fallback']),z=short(r['z_axis']),e=short(r['E_pre']),y=short(r['proxy_axis']),
            exact=[intern(r[k]) for k in ('z_axis','proxy_axis','E_pre','b_weight','w_sum','w_sum_upper')])
        cases[i]['rows'].append(entry)
    need(len(cases)==618 and all(len(x['rows'])==6 for x in cases),'HTML table cardinality')
    blob=dump(dict(cases=cases,values=values)).replace('<',r'\u003c')
    return (Path(__file__).with_name('table.template').read_text('utf-8').replace('%%DATA%%',blob)).encode()
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    with (root/'Lantern-results.html').open('xb') as f:f.write(build((root/'results/rows.csv').read_bytes()))
