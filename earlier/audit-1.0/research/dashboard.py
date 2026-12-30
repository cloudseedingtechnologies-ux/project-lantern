"""Generate a standalone offline audit report from checked receipts."""
from pathlib import Path
import json,sys,csv
R=Path(__file__).resolve().parents[1]
J=lambda p:json.loads((R/p).read_bytes())
data=J('evidence/aggregate/frozen.json')
tests=J('fixtures/test-report.json')
cases=data['eight_thread_rows']
chart=''
for x in cases:
    delta=x['delta_qps_pct']
    cols=''
    for m,c in [('dense','d'),('lantern','l')]:
        v=x[m+'_qps']
        cols+=f'<div class="bar"><span>{m.capitalize()}</span><div><b class="{c}" style="width:{v/120:.5f}%"></b></div><strong>{v:,.1f}</strong></div>'
    chart+=f"""<section class="measure"><div class="context"><b>{x['P']//8}K</b><em class="{'gain' if delta>0 else 'loss'}">{delta:+.2f}%</em></div><div class="bars">{cols}</div></section>"""
def table(cols,rows):
    return '<div class="table"><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
traffic=table(['Batch counter','8K','16K','32K'],[[k]+[f'{x[q]:,}' for x in cases] for k,q in [('Dense V blocks','dense_total_4k_blks'),('Lantern V blocks','lantern_total_4k_blks'),('Ordinary ops','lantern_plain_ops'),('Fixed ops','lantern_fixed_ops'),('Ring enters','lantern_enter_syscalls')]])
bound=table(['Target','Dense','V71.1','V72'],[[lim,'No trace','No trace','No trace'] for lim in ['1 ms','2 ms','Flat · 5 ms']])
obs=tests['observed']
allrows=[]
with (R/'evidence/aggregate/track3.csv').open() as f:
    for x in csv.DictReader(f):
        allrows.append([str(int(x['P'])//8)+'K',x['regime'][3:],('Hot K' if x['mode'].startswith('HOT') else 'Cold'),x['n_threads'],x['B'],x['dense_qps'],x['lantern_qps'],x['speedup_vs_dense']+'×'])
matrix=table(['Size','Profile','Mode','Threads','Batch','Dense QPS','V71 QPS','Ratio'],allrows)
page="""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Lantern • The 32K reversal</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#192e3d;background:#f3f2ea;font:16px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main,header>div,footer{max-width:1180px;margin:auto;padding:0 34px}
header{color:#f8f8f0;background:#102b3a;border-top:6px solid #efb66f}header>div{padding-top:30px;padding-bottom:42px}
.top,.label,summary,footer{font:700 12px/1.55 ui-monospace,monospace;letter-spacing:1.4px;text-transform:uppercase}
.top{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:#b5dedb;border-bottom:1px solid #3c5662;padding-bottom:18px}
.hero{display:grid;grid-template-columns:1fr 230px;align-items:center;gap:14px}
h1,h2{font-family:Georgia,serif;font-weight:400;margin:0;letter-spacing:-.035em;line-height:1.06}
h1{font-size:clamp(40px,5.5vw,75px);margin:34px 0 15px}
h2{font-size:32px;margin:10px 0 16px}
header p{font-size:18px;color:#d1dfe3;max-width:720px;margin:0}header strong{color:#fed48b}
svg{display:block;width:100%;max-width:235px}
main{padding-top:26px}
.grid{display:grid;grid-template-columns:1.25fr 1fr;gap:18px;margin-bottom:18px}
article,details{background:#fffefa;border:1px solid #d7d9cf;border-radius:12px;padding:26px;min-width:0}
.label{color:#156960}p{margin:10px 0 0} .small{font-size:14px;color:#485e67}
.measure{display:flex;align-items:center;gap:18px;padding:18px 0;border-top:1px solid #dedfd7}
.context{width:70px}.context b{display:block;font-size:23px}.context em{font:700 14px/1.45 system-ui;white-space:nowrap}
.bars{flex:1;display:grid;gap:6px}.bar{display:grid;grid-template-columns:57px minmax(30px,1fr) 68px;gap:10px;align-items:center;font-size:14px}
.bar>div{background:#f1f2ec;border-radius:3px}.bar strong{text-align:right}.bar b{display:block;height:13px;border-radius:3px}
.d{background:#53718c}.l{background:#087b70}.gain{color:#007264}.loss{color:#a34321}
.table{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:14px}
td,th{text-align:right;padding:10px 6px;border-top:1px solid #dfe1d9}th{color:#435b67;font-size:13px}td:first-child,th:first-child{text-align:left;padding-left:0}td:last-child,th:last-child{padding-right:0}
aside{background:#e4f1e8;padding:14px 16px;border-radius:6px;font-size:15px;margin:14px 0 0}
section.dark{border-radius:12px;background:#173a4a;color:#f1f6ef;display:grid;grid-template-columns:1fr 1fr;gap:24px;padding:26px;margin-bottom:18px}
.dark .label{color:#f7c982}.dark p{color:#e1edf0}.dark strong{color:#ffda99}
.formula{display:flex;align-items:center;justify-content:center;gap:16px;text-align:center;background:#102c3b;border-radius:8px;padding:18px 4px}
.formula div{font-size:14px;color:#c6d9de}.formula b{font:400 48px/1 Georgia;display:block;color:#ffcf84;margin:0 0 10px}
.numbers{display:flex;gap:26px;flex-wrap:wrap;margin:19px 0}.numbers b{font:400 38px/1.2 Georgia;display:block}.numbers>div{font-size:13px}
summary{cursor:pointer}details[open] summary{margin-bottom:20px}footer{color:#435b67;letter-spacing:1px;padding-top:24px;padding-bottom:32px}
@media(max-width:950px){.grid{grid-template-columns:1fr}section.dark{grid-template-columns:1fr}.hero{grid-template-columns:1fr 150px}}
@media(max-width:660px){.hero{display:block}.hero svg{width:115px;margin:15px auto -16px}main,header>div,footer{padding-left:14px;padding-right:14px}article,details,section.dark{padding:17px}h2{font-size:27px}.bar{grid-template-columns:48px 1fr 57px;font-size:12px;gap:5px}.measure{gap:6px}.context{width:57px}.context em{font-size:12px}td,th{font-size:12px;padding:9px 4px}.numbers{gap:17px}}
@media(max-width:370px){.formula{gap:10px}.formula b{font-size:37px}.formula div{font-size:12px}}
@media print{body{background:white;-webkit-print-color-adjust:exact;print-color-adjust:exact}.grid{display:block}article,section.dark,details{break-inside:avoid;margin:12px 0}details{display:none}}
</style></head>
<body><header><div><div class="top"><span>Constellation Crew &nbsp; / &nbsp; Lantern &nbsp; 71</span><span>Private audit &nbsp; · &nbsp; 27 Dec 2026 UTC</span></div>
<div class="hero"><div><h1>The 32K reversal</h1><p>Lantern requested <strong>95.39% fewer V blocks</strong> than dense and served <strong>7.97% fewer queries per second</strong> in the frozen batch test. The strongest lead is the timing and number of small reads.</p></div>
<svg role="img" aria-label="Meowbooks examines a glowing point on the performance chart" viewBox="0 0 240 200" fill="none" stroke-linecap="round" stroke-linejoin="round">
<path d="M17 112 66 47 120 76 178 26 218 76" stroke="#4d7a83" stroke-dasharray="3 5" stroke-width="2"/>
<g fill="#fbc779"><circle cx="17" cy="112" r="3"/><circle cx="66" cy="47" r="4"/><circle cx="178" cy="26" r="4"/><path d="M220 53l3 10 9 3-9 3-3 10-3-10-9-3 9-3zM103 9l2 7 7 2-7 2-2 7-2-7-7-2 7-2z"/></g>
<path d="M49 108 42 49 83 76Q103 68 121 75L153 44 156 109Q180 160 111 169Q30 173 49 108Z" fill="#d9eee1" stroke="#d9eee1" stroke-width="4"/>
<path d="M55 84 53 65 70 79M129 79 146 62 145 89" fill="#eeab76"/>
<g stroke="#173a4a" stroke-width="3"><circle cx="77" cy="111" r="19"/><circle cx="130" cy="111" r="19"/><path d="M96 110Q103 105 111 110M48 101l10 5M148 104l7-4M100 133q-6 10-12 2m12-2q6 10 13 2"/><path d="M78 106v9M130 106v9" stroke-width="6"/></g>
<path d="M94 124h13l-7 9z" fill="#a65736"/><path d="m19 133 43 2m-31 16 31-10m74-9 41-8m-41 14 35 5" stroke="#8eb7b3" stroke-width="2"/>
<path d="M39 180h163" stroke="#57928c" stroke-width="2"/><path d="m185 145 31 34" stroke="#f8c273" stroke-width="10"/>
<circle cx="172" cy="129" r="27" fill="#153848" stroke="#f8c273" stroke-width="6"/><path d="m155 140 9-13 9 5 14-18" stroke="#82e1c9" stroke-width="3"/><circle cx="173" cy="132" r="4" fill="#ffd98b"/>
</svg></div></div></header>
<main><div class="grid"><article><div class="label">01 &nbsp; Frozen receipts &nbsp; · &nbsp; QPS</div><h2>One win across three sizes</h2><p class="small">Realistic, hot K and cold V. Batch of 64, eight threads, eight slots per worker and τ = 0.10. Bars share a 0–12,000 QPS scale.</p>
<div style="height:16px"></div>@CHART@
<p class="small">Reported node-b medians. Across the full 27-cell matrix, all four wins occurred at 16K.</p></article>
<article><div class="label">02 &nbsp; Trace clues &nbsp; · &nbsp; per batch</div><h2>More small reads at 32K</h2>@TRAFFIC@
<aside><strong>6.95× more ordinary reads</strong> from 16K to 32K. Zero fixed operations at both sizes weakens a simple buffer-only explanation.</aside>
<p class="small">Blocks are 4 KiB. Operation and enter counts cover Lantern. The last repetition supplied counters. The timing median may come from another repetition.</p></article></div>
<section class="dark"><div><div class="label">03 &nbsp; Numerical gate</div><h2>Agreement can hide a failure</h2><p>With uniform weights, the middle term is lost during accumulation. Reordering restores one. <strong>All 56 replay rows matched</strong>, including 20 wrong successes, 20 exact controls and 16 declines.</p></div><div class="formula"><div><b>0</b>Lantern</div><div><b>0</b>Dense</div><div><b>1</b>Exact</div><div><b>100%</b>Relative error</div></div></section>
<div class="grid"><article><div class="label">04 &nbsp; Serving evidence</div><h2>Capacity remains unknown</h2>@BOUND@<p class="small">Each cell needs matched open-loop trials with independently checked outputs, arrival-to-finish p99, accounting for losses and full drain. Batch time divided by 64 cannot supply a percentile.</p></article>
<article><div class="label">05 &nbsp; Synthetic attacks only</div><h2>Where trust breaks</h2>
<div class="numbers"><div><b>@R@</b>Rejected</div><div><b>@H@</b>Held</div><div class="loss"><b>@F@</b>False acceptance</div></div><p>A false answer passed when the observer and its trusted digests were replaced too. Keep the observer independent and replay the proofs.</p></article></div>
<details><summary>Explore all 27 frozen batch conditions</summary>@MATRIX@<p class="small">Ratio is Lantern throughput divided by dense throughput. No missing conditions were filled in.</p></details>
</main><footer>Senior inspector &nbsp; / &nbsp; Meowbooks &nbsp; · &nbsp; Source review and CPU replay by Codex in Cloud</footer></body></html>
"""
for key,val in {'CHART':chart,'TRAFFIC':traffic,'BOUND':bound,'R':obs['reject'],'H':obs['hold'],'F':obs['FALSE ACCEPT'],'MATRIX':matrix}.items():page=page.replace('@'+key+'@',str(val))
with Path(sys.argv[1]).open('x',encoding='utf8') as f:f.write(page)
