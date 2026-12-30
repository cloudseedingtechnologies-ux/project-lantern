"""Rebuild the standalone release dashboard from deterministic evidence."""
import json
from pathlib import Path

def render(root):
    def read(name):
        return json.loads((root/(name+'.json')).read_bytes())
    s=read('summary')
    t=read('timing')
    a=read('reconstructed')['heads']
    e=read('example-result')
    gates=['transfer','registration','agreement','numerical','certificate','lineage','resources','deadline','sustainable','downstream']
    captions=['Transfer inventory','Workload & build','Observer agreement','Vector accuracy','Proof replay','Fallback ledger','Resource accounting','Observed deadline','Sustained throughput','Downstream task']
    notes=['All four files present','Recipe and source pinned','Return and work records agree','6 of 6 within tolerance',
           '2 budgets · 3 direct · 1 finite','10 of 10 tasks closed','Three simulated workers','6 of 6 correct by 2 ms',
           'One short exploratory run','All six argmax labels match']
    cards=''
    for i,(g,name,note) in enumerate(zip(gates,captions,notes),1):
        decision=s['gates'][g]
        cards+=f'<div class="cell"><span>{i:02}</span><b>{name}</b><em class="{decision}">{decision}</em><small>{note}</small></div>'
    dots=''
    for row in a['rows']:
        i=row['trial']
        ink='ok' if row['decision']=='correct' else 'bad'
        extra=' injected' if row['fp32_match']=='offset' else ''
        dots+=f'<span class="{ink}{extra}" title="Trial {i}, {row["decision"]}. Without offset {row["without_offset"]}">{i:02}</span>'
    plots=t['plots']
    grid=''
    for tick in (0,2,4,6):
        y=172-tick*24
        grid+=f'<path d="M38 {y}H424" stroke="#d6e1df"/><text x="12" y="{y+4}">{tick}</text>'
    for r in plots['growth']:
        x=38+(r['seconds']-1)*34
        grid+=f'<text x="{x}" y="194" text-anchor="middle">{r["seconds"]}s</text>'
    for k,color in [('early_mean','#287b7b'),('late_mean','#a73e32')]:
        points=[(38+(r['seconds']-1)*34,172-r[k]*24) for r in plots['growth']]
        grid+=f'<polyline stroke="{color}" fill="none" stroke-width="3.3" points="'+' '.join(f'{x},{y:.2f}' for x,y in points)+'"/>'
        for x,y in points:
            grid+=f'<circle cx="{x}" cy="{y:.2f}" r="4.5" fill="{color}"/>'
    deadlines=''
    for j,r in enumerate(plots['deadlines']):
        y=18+j*46
        v=r['correct_on_time']
        w=(v-970)*9
        deadlines+=f'<text x="1" y="{y+16}">{r["deadline_ms"]} ms</text><rect x="56" y="{y}" width="270" height="22" rx="3" fill="#e7eeed"/><rect x="56" y="{y}" width="{w}" height="22" rx="3" fill="{("#287b7b" if v>=990 else "#b44b38")}"/><text x="336" y="{y+16}">{v} / 1,000</text>'
    rates=''.join(f'<tr><td>{r["arm"]}</td><td>{r["offered"]:,}</td><td>{r["displayed"]:,.1f}</td><td>{r["if_same_v1_boundaries"]}</td><td>HOLD</td></tr>' for r in t['rates'])
    counts=''.join(f'<li>{k.replace("_"," ")} <strong>{r["matched"]} / {r["total"]}</strong></li>' for k,r in s['counts'].items())
    total=sum(v['total'] for v in s['counts'].values())
    checks=sum(v['matched'] for v in s['counts'].values())
    fb=e['time']['observed']['fallback']
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project Lantern • Evidence Auditor 1.1</title>
<style>
*{{box-sizing:border-box}}body{{background:#f4f4ed;color:#172e39;font:16px/1.5 system-ui,sans-serif;margin:0}}main{{max-width:1160px;margin:auto;padding:30px 26px}}header{{background:#102c3c;color:#fff;padding:38px 42px;border-radius:20px;display:flex;align-items:center;justify-content:space-between;gap:24px}}header svg{{width:26%;min-width:210px}}header p{{color:#d0dfdf;max-width:650px;margin-bottom:0}}h1,h2,h3,p{{margin:0 0 12px}}h1,h2{{font-family:Georgia,serif;font-weight:normal;line-height:1.06}}h1{{font-size:clamp(36px,5.3vw,70px);letter-spacing:-.04em;margin:18px 0 22px}}h2{{font-size:clamp(25px,3vw,36px);letter-spacing:-.025em}}h3{{font-size:19px;line-height:1.25}}.eyebrow,small,em,.cell span,footer{{font:600 12px/1.5 ui-monospace,monospace;letter-spacing:.025em}}.eyebrow{{color:#187369;letter-spacing:.13em;margin:0 0 10px;text-transform:uppercase}}header .eyebrow{{color:#88e1c5}}em{{padding:4px 9px;border-radius:6px;display:inline-block}}.PASS{{background:#c9f1e3;color:#0c5647}}.HOLD{{background:#ffdfa1;color:#673b06}}.FAIL{{background:#f9dcd3;color:#7b2725}}section{{margin-top:23px;padding:28px;background:#fff;border:1px solid #d8dfdb;border-radius:16px;min-width:0}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}.coverage{{display:grid;grid-template-columns:1fr 1fr;gap:0 26px;margin-top:18px}}.cell{{display:grid;grid-template-columns:26px auto max-content;align-items:center;border-top:1px solid #dbe4e2;padding:11px 0;gap:2px 7px}}.cell span{{color:#58807e}}.cell small{{grid-column:2/-1;color:#486470;font-weight:400;letter-spacing:0}}.heads{{display:grid;grid-template-columns:repeat(10,1fr);gap:5px;margin:20px 0 12px}}.heads span{{display:grid;place-items:center;aspect-ratio:1;border-radius:50%;font:bold 12px monospace}}.ok{{background:#c7ebdf;color:#075841}}.bad{{background:#f6d5ce;color:#8c271c}}.injected{{outline:2px solid #a03222;outline-offset:-2px}}.hint{{font-size:14px;color:#425e65}}.dark{{background:#163948;color:#f0f7f5;border-color:#163948}}.dark .eyebrow{{color:#97e3cc}}.dark p{{color:#d4e5e3}}.dark b{{color:#ffdaa2}}svg{{display:block;width:100%;height:auto}}.chart text{{font:13px system-ui;fill:#395662}}.chart{{margin:15px 0 10px}}.kpi{{font-size:34px;font-weight:650;letter-spacing:-.04em;margin-bottom:8px}}.teal{{color:#176d62}}.red{{color:#a73e32}}.banner{{border-left:4px solid #dab164;background:#fff5dc;padding:14px 17px;margin-top:12px;border-radius:0 7px 7px 0}}table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;margin:14px 0;text-align:left}}th,td{{padding:10px 7px;border-bottom:1px solid #d7e0e0;overflow-wrap:anywhere}}th{{font-size:13px;color:#375861}}ul{{padding-left:19px}}li{{margin-bottom:7px}}.checks{{padding:0;list-style:none}}.checks li{{display:flex;justify-content:space-between;border-bottom:1px solid #dee7e2;padding:5px;text-transform:capitalize}}.checks strong{{font-variant-numeric:tabular-nums}}pre{{background:#edf4f1;padding:16px;font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere;border-radius:8px}}summary{{cursor:pointer;color:#155c54;font-weight:650}}footer{{padding:28px 6px;color:#546568}}p:last-child{{margin-bottom:0}}@media(max-width:850px){{main{{padding:14px}}.grid,.coverage{{grid-template-columns:1fr;gap:0}}header,section{{padding:21px}}.heads span{{font-size:clamp(10px,2.1vw,14px)}}.cell b{{font-size:14px}}header svg{{min-width:135px}}table{{font-size:13px;table-layout:fixed}}td,th{{padding:7px 3px}}}}@media(max-width:555px){{header svg{{display:none}}section{{padding:16px;margin-top:14px}}.heads{{gap:3px}}th,td{{font-size:11px}}.cell{{grid-template-columns:18px auto max-content}}}}@media print{{body{{background:white}}header,section{{break-inside:avoid}}*{{print-color-adjust:exact}}main{{padding:0}}}}
</style></head><body><main>
<header><div><div class="eyebrow">Constellation Crew &nbsp; / &nbsp; Evidence Auditor 1.1.0</div><h1>Project Lantern</h1>
<em class="PASS">{checks} / {total} EXPECTED</em> <em class="HOLD">REAL V72 · HOLD</em>
<p>All synthetic checks reproduced, including a historical false acceptance. The receiver can verify a proof that a computation failed. A valid proof alone never makes the answer correct.</p></div>
<svg viewBox="0 0 250 190" role="img" aria-label="Meowbooks examining a lantern under a constellation">
<circle cx="124" cy="94" r="84" fill="#193e50"/><path d="M13 84L55 41 100 56 155 20 197 45 233 20" stroke="#81c1bf" fill="none" stroke-dasharray="4 5"/>
<g fill="#ffdf95"><circle cx="13" cy="84" r="3"/><circle cx="55" cy="41" r="4"/><circle cx="100" cy="56" r="3"/><circle cx="155" cy="20" r="5"/><circle cx="197" cy="45" r="3"/><circle cx="233" cy="20" r="4"/></g>
<path d="M40 104 L36 64 66 83 Q90 76 104 83 L135 62 133 105 Q151 166 86 167 Q25 166 40 104Z" fill="#9edccc" stroke="#102c3c" stroke-width="4"/>
<path d="M46 81L49 100 63 91 M126 80L110 91 124 98" fill="#518f91"/><path d="M52 125H18 M53 132 L23 141 M121 125 H152 M119 132L148 140" stroke="#d1eee5" stroke-width="2"/>
<g stroke="#183645" stroke-width="3" fill="none"><circle cx="67" cy="114" r="15"/><circle cx="109" cy="114" r="15"/><path d="M82 113h12 M80 139q5 6 9-1 5 7 10 1"/></g>
<g fill="#163646"><circle cx="72" cy="114" r="5"/><circle cx="114" cy="114" r="5"/><path d="M83 131h12l-6 6Z"/></g>
<circle cx="189" cy="123" r="42" fill="#ffd589" opacity=".11"/><path d="M175 93Q174 67 189 67Q204 67 203 93" stroke="#ffdc95" stroke-width="4" fill="none"/>
<path d="M167 100h44l-4 51h-36Z" fill="#efae57"/><path d="M189 110Q168 137 189 145Q210 137 189 110Z" fill="#fff1b4"/><path d="M164 97H214 M164 155H214" stroke="#ffdfa1" stroke-width="8" stroke-linecap="round"/></svg></header>
<section><div class="eyebrow">01 &nbsp; / &nbsp; Complete example · run-A · trial-1</div><h2>Nine passes, one open question</h2>
<p>The six arrivals all produced correct vectors on time. A 3 ms simulated window cannot establish sustained throughput.</p><div class="coverage">{cards}</div></section>
<div class="grid"><section><div class="eyebrow">02 &nbsp; / &nbsp; Captured outputs</div><h2>What the bytes say</h2>
<div class="kpi"><span class="teal">{a['counts']['correct']} correct</span> · <span class="red">{a['counts']['incorrect']} wrong</span></div>
<div class="heads" aria-label="Green circles are correct. Salmon circles are incorrect. Outlines indicate deliberate offsets.">{dots}</div>
<p class="hint">Zero-based trial IDs. Green meets 10% relative L2. Salmon fails. Outlined trials have a deliberate +¼ offset.</p>
<p><b>Seven of nine offsets changed the verdict.</b> Trials 28 and 42 fail even without the offset. Removing the injection yields 45 correct and 15 wrong in the specified model.</p>
<p>The 56 older cancellation cases give 20 correct returns, 20 incorrect returns and 16 declines.</p></section>
<section class="dark"><div class="eyebrow">03 &nbsp; / &nbsp; Receiver interpretation</div><h2>Four different questions</h2>
<p><b>Exact-real accuracy.</b> Positive-series bounds and an independent squared-distance calculation decide all 60 heads. All 300 archived component ceilings check out. The additive budget certifies 21 of the 38 correct results.</p>
<p><b>Specified floating point.</b> All 60 captured vectors match the bit model with scheduled offsets. That includes every inaccurate result.</p>
<p><b>High precision.</b> A 96-digit point calculation agrees on all 60 decisions. The enclosing intervals provide the proof.</p>
<p><b>Unknown completions.</b> The archive reveals the hidden values. The small q4 example checks an explicitly registered set of three completions. Broader guarantees remain open.</p>
<p><b>Task risk.</b> One control swaps two close coordinates, preserving vector accuracy while reversing the winning label.</p></section></div>
<section><div class="eyebrow">04 &nbsp; / &nbsp; Observed work · first 1.1 ms</div><h2>Two routes through fallback</h2>
<svg viewBox="0 0 720 160" class="chart" role="img" aria-label="CPU lanes. q1 refines on two workers, q2 retries on the third and finishes first.">
<g stroke="#cfdddc"><path d="M70 36H690M70 77H690M70 118H690"/><path d="M70 18V131M350 18V131M630 18V131" stroke-dasharray="4 3"/></g>
<text x="8" y="41">cpu0</text><text x="8" y="82">cpu1</text><text x="8" y="123">cpu2</text>
<g fill="#d1eee4"><rect x="98" y="23" width="84" height="26" rx="5"/><rect x="321" y="64" width="140" height="26" rx="5"/><rect x="328" y="105" width="112" height="26" rx="5"/><rect x="468" y="64" width="168" height="26" rx="5"/><rect x="473" y="105" width="84" height="26" rx="5"/></g>
<g fill="#ffe2ae"><rect x="244" y="23" width="61" height="26" rx="5"/><rect x="356" y="23" width="50" height="26" rx="5"/></g>
<g stroke="#417c86" stroke-dasharray="3 2" fill="none"><path d="M305 36L321 77M305 36L328 118M440 118L468 77M406 36L473 118"/></g>
<text x="120" y="41">q0</text><text x="260" y="41">q1</text><text x="371" y="41">q2</text><text x="349" y="82">q1 · child 0</text><text x="345" y="123">q1 · child 1</text><text x="503" y="82">q1 · join</text><text x="480" y="123">q2 · dense</text>
<text x="70" y="151">0 ms</text><text x="333" y="151">0.5 ms</text><text x="615" y="151">1 ms</text></svg>
<p>q1 declined its first attempt and joined two children. q2 stopped after two of eight units, rerouted and finished ahead of q1. The next three arrivals are outside this view.</p>
<p class="hint">Fallback occupied {fb['worker_ns']/1000:.0f} μs of worker time over {fb['union_ns']/1000:.0f} μs of wall time with {fb['overlap_excess_ns']/1000:.0f} μs overlap. The full simulation accounts for 1.70 ms CPU, 1 MiB peak memory, 3,072 application read bytes and zero simulated device traffic.</p>
<div class="banner"><b>Historical timing gap.</b> v1 accepted 0, 250 and 1,550 ms of producer fallback labels with unchanged rankings and a 0.9 ms witness. In a separate v1.1 control the 250 ms claim fails on span disagreement, lifetime and worker overlap.</div></section>
<div class="grid"><section><div class="eyebrow">05 &nbsp; / &nbsp; Queue growth</div><h2>Short windows hide drift</h2>
<p class="hint">Mean outstanding requests versus run duration<br><b class="teal">● Early window</b> &nbsp; <b class="red">● Late window</b></p>
<svg viewBox="0 0 438 207" class="chart" role="img" aria-label="Mean outstanding rises from 1.37 to 5.50 in late windows as duration grows.">{grid}</svg>
<p>At 6 seconds p99 is still 3.97 ms, but the queue screen fails. By 12 seconds p99 reaches 6.94 ms.</p><p class="hint">A harmless shift raised fixed-time samples while the time-weighted mean stayed at 0.25 in every decile.</p></section>
<section><div class="eyebrow">06 &nbsp; / &nbsp; Correct by deadline</div><h2>Count every arrival</h2>
<p class="hint">Correct on time per 1,000 scheduled arrivals<br>Detail scale 970–1,000 · dotted line at 990</p>
<svg viewBox="0 0 438 207" class="chart" role="img" aria-label="1, 2, 5, 10 ms yield 975, 985, 993, 997 correct on time.">{deadlines}<path d="M236 8V183" stroke="#172e39" stroke-width="2" stroke-dasharray="3 3"/><text x="49" y="203">970</text><text x="222" y="203">990</text><text x="306" y="203">1,000</text></svg>
<p>The 5 and 10 ms endpoints pass the 99% deadline test. Every trace has one wrong, one unfinished and one dropped job, so all four fail the stricter sustained-throughput screen.</p></section></div>
<section><div class="eyebrow">07 &nbsp; / &nbsp; Cobalt • reported figures</div><h2>Which clock measured the rate?</h2>
<table><thead><tr><th>Method</th><th>Offer QPS</th><th>Shown QPS</th><th>If v1 boundaries match</th><th>Evidence</th></tr></thead><tbody>{rates}</tbody></table>
<p>ColdAll exceeds the stated offer. This is impossible for a closed cohort with the same arrivals and a drain-inclusive denominator. Obtain counts, exact windows, drain and aggregation before comparing rates.</p>
<p class="hint">A separate synthetic trial paired six session blocks. Median B−A p99 was −75 μs, with a [−80, −70] μs order-statistic interval. The nominal 96.875% coverage assumes independent, identically distributed continuous differences. These deterministic trials exercise the method only.</p></section>
<div class="grid"><section><div class="eyebrow">08 &nbsp; / &nbsp; Compatibility</div><h2>Preserve the old result</h2>
<ul class="checks">{counts}</ul>
<p>v1 evaluated 12 submissions and rejected 40. The colluding-observer fixture still qualifies under the historical rules. Its v1.1 certificate stays on HOLD because the old records lack replayable proof bytes.</p>
<p class="hint">An observer and producer under common control can fabricate an internally consistent history. Neither a hash nor an offline replay establishes who ran the original work.</p></section>
<section><div class="eyebrow">09 &nbsp; / &nbsp; Before a real V72 decision</div><h2>Evidence still needed</h2>
<ul><li>Original V72 bundle, exact build, binary, flags, field mapping and theorem-to-code correspondence.</li><li>Precommitted workloads, routes, offered arrivals, window definitions, search history, independent paired resets and deadlines.</li><li>Raw Q/K/V, masks, logits, retained and omitted pages, returned bytes, full error chain and task labels.</li><li>Worker clock coverage, device identity, mount, memory, traffic, retries, drain and both consumer and producer records.</li></ul>
<p class="hint">See COBALT.md for a minimal export. The current runner supports a small synthetic profile. Hardware results and real speedups remain unqualified.</p></section></div>
<section><div class="eyebrow">10 &nbsp; / &nbsp; Reproduction</div><h2>Replay offline</h2><p>Verify the ZIP separately, extract it and run these commands inside the release. Use a fresh output path for every run.</p><pre>sha256sum --strict --quiet -c SHA256SUMS
python3.12 -IBS replay.py
python3.13 -IBS replay.py
python3 -IBS lantern11.py audit example/submission --pins example/custody/pins.json --out ../assessment.json</pre>
<details><summary>Where to inspect individual decisions</summary><p>Open evidence/results/reconstructed.json for numerical statements, controls.json for mutations, timing.json for paired units and plots, legacy.json for the original cases and recovery.json for the interrupted and fresh receipts. SCHEMA.md explains the ten verdicts.</p></details></section>
<footer>PROJECT LANTERN &nbsp; / &nbsp; CLOUD SEEDER · ASTRA · COBALT / NEON · CARBON · CODEX DESKTOP & CLI &nbsp; / &nbsp; SYNTHETIC CPU STUDY</footer>
</main></body></html>"""

