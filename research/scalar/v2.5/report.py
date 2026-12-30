"""Offline report. Run in the release directory, with a new PDF path as argument."""
import sys,math,json,io
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.utils import ImageReader
from matplotlib.mathtext import math_to_image
from PIL import Image
for n,s in [('R',''),('B','-Bold'),('I','-Oblique'),('J','-BoldOblique')]:
    fm.registerFont(TTFont(n,'/usr/share/fonts/truetype/dejavu/DejaVuSans'+s+'.ttf'))
fm.registerFontFamily('R',normal='R',bold='B',italic='I',boldItalic='J')
target=Path(sys.argv[1])
if target.exists():raise ValueError('choose unused filename')
def read(p):return json.loads(Path(p).read_bytes())

W=620;H=840;L=42;R=578;T=R-L
c=Canvas(str(target),pagesize=(W,H),invariant=1)
c.setAuthor('Constellation Crew');c.setTitle('Lantern | A100 review and v2.5')
navy='#112E41';teal='#01695C';grey='#425D6E';muted='#547080';mint='#E1F3EF';amber='#8B450E';gold='#F9EEDB';light='#F0F5F7';white='#FFFFFF'
def rect(x,y,w,h,fill):
    c.setFillColor(HexColor(fill));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def text(x,y,s,f='R',sz=11,col=navy,right=False):
    c.setFont(f,sz);c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x,H-y,str(s))
def start(i,topic,title):
    rect(0,0,W,7,teal)
    text(L,35,'CONSTELLATION     /     PROJECT LANTERN','B',9,teal)
    text(R,35,'EVIDENCE ENGINE      2.5','B',9,grey,1)
    rect(L,45,T,1,light)
    text(L,71,topic.upper(),'B',10,teal)
    text(L,106,title,'B',23)
    if fm.stringWidth(title,'B',23)>T:raise ValueError(title)
    rect(L,796,T,1,light)
    text(L,815,'28 DEC 2026    /    RESEARCH BRANCH    ·    REAL V72 HOLD','B',8,grey)
    text(R,815,f'0{i}   /   06','B',9,teal,1)
def para(y,s,sz=11.4,col=navy,bg=None,limit=None):
    pad=11 if bg else 0
    p=Paragraph(s,ParagraphStyle('P',fontName='R',fontSize=sz,leading=sz*1.38,textColor=HexColor(col)))
    h=p.wrap(T-2*pad,H)[1]+2*pad
    if limit and y+h>limit:raise ValueError((y,y+h,limit,s[:35]))
    if bg:
        rect(L,y,T,h,bg);rect(L,y,3,h,amber if bg==gold else teal)
    p.drawOn(c,L+pad,H-y-h+pad)
    return y+h
def lab(y,s):
    text(L,y,s,'B',14,teal)
def matrix(y,head,rows,ws,h=26,hi=(),size=10.1):
    if sum(ws)!=T:raise ValueError(sum(ws))
    for ix,row in enumerate([head]+rows):
        marked=ix in hi
        rect(L,y,T,h,navy if not ix else mint if marked else (light if ix%2 else white))
        x=L
        for j,(w,s) in enumerate(zip(ws,row,strict=True)):
            f='B' if not ix or marked else 'R';sz=size if ix else size-.5
            if fm.stringWidth(str(s),f,sz)>w-11:raise ValueError((s,w,round(fm.stringWidth(str(s),f,sz))))
            text(x+(w-7 if j else 7),y+h/2+3.6,s,f,sz,white if not ix else teal if marked else navy,j>0)
            x+=w
        y+=h
    return y
def mathline(y,s,maxh=29):
    buf=io.BytesIO()
    math_to_image('$'+s+'$',buf,format='png',dpi=300,color=navy)
    buf.seek(0);im=Image.open(buf);w,h=im.size
    scale=min(maxh/h,(T-5)/w,.37)
    c.drawImage(ImageReader(im),(W-w*scale)/2,H-y-h*scale,w*scale,h*scale,mask='auto')
def finish():c.showPage()

import csv
def rows(name):return list(csv.DictReader(open('measured/'+name+'.csv')))
D=read('measured/audit.json')
pairs=[r for r in rows('timings') if r['T']=='131076' and r['B']=='8']
layers=rows('layers')[-5:]
start(1,'01    /    Mission 5     •     Qwen2.5-7B-Instruct','What the A100 actually won')
para(129,'<b>Keep Split-K.</b> At 128K and batch eight, V72.11 cut the five-layer mean from 122.72 to 9.94 ms. The stronger dense comparison shares keys and values across seven heads and takes 2.78 ms. That is the target for the next run.',12,bg=mint,limit=225)
lab(251,'Resident attention time by layer at 128K')
text(L,271,'Whole batch, milliseconds. Lower is faster. Both series start at zero.','R',10,grey)
for j,(color,label) in enumerate([(teal,'V72.11'),(navy,'Dense GQA')]):
    a=L+340+90*j;rect(a,242,9,9,color);text(a+15,250,label,'B',9,color)
for x in range(0,21,5):
    xx=96+21*x;rect(xx,304,1,220,'#D7E2E6');text(xx-3,298,str(x),'R',9,grey)
for i,row in enumerate(pairs):
    y=309+44*i
    text(L,y+18,'L%02d'%int(row['L']),'B',11)
    for j,(k,col) in enumerate([('candidate_ms',teal),('gqa_ms',navy)]):
        ms=float(row[k]);rect(96,y+15*j,21*ms,11,col)
        text(102+21*ms,y+10+15*j,f'{ms:.2f}','B',9.2,col)
matrix(544,('Comparator','Mean, ms','Time / V72.11','V72.11 wins'),[
('V72.10','122.718','12.35×','4 of 5'),('Dense per head','11.173','1.12×','3 of 5'),('Dense GQA','2.780','0.28×','0 of 5')],[171,112,128,125],26,(3,))
para(669,'<b>Across six lengths, two batches and five layers, dense GQA was faster in all 60 comparisons.</b> It has the closer data layout and no certification obligation. V72.11 did beat dense per-head time on average at 128K, B=8.',11.1,limit=737)
para(737,'A100-SXM4-40GB. Ratios use arithmetic means of the five layer p50 values. These CUDA events exclude setup, sealing and host verification. They cannot establish model throughput.',9.5,grey,limit=787)
finish()
start(2,'02    /    The next experiment','Two routes to a faster kernel')
para(128,'Cobalt proposed reducing Stage 0 to 0.45 ms and selection to 0.15 ms. Substituting those two targets in the saved layer timings gives a testable prediction for each layer.',limit=196)
mathline(192,r"\widehat t=t_{\mathrm{V72.11}}-t_{\mathrm{S0}}-t_{\mathrm{select}}+0.60\ \mathrm{ms}",24)
table=[]
for a in pairs:
    m=lambda k:float(a[k])
    table.append(('L%02d'%int(a['L']),f"{m('s0_ms')+m('select_ms'):.3f}",f"{m('t15_ms')+m('t2_ms'):.3f}",f"{m('projected_ms'):.3f}",f"{m('gqa_ms'):.3f}",f"{m('gqa_ms')/m('projected_ms'):.2f}×"))
matrix(239,('Layer','S0 + select','T1.5 + T2','Model','Dense GQA','Speed ratio'),table+[('Mean','3.069','4.889','7.470','2.780','0.37×')],[63,99,99,81,97,97],26,(2,6))
para(415,'Times in ms at 128K, B=8. Ratio divides dense GQA time by modeled time. The model holds the other costs and the timing residual fixed. Stage medians come from separate runs. These projections are neither measured speeds nor hard lower bounds.',10,grey,limit=482)
lab(500,'L07 has just 13.37 microseconds to spare')
para(516,'To reach 2× on this layer, the two stages together must fit within 0.61337 ms under this model. Saving 2.36 ms looks attractive. One additional synchronization or extra traffic could erase the margin. L07 had no rescues.',limit=582)
lab(608,'L00 and L27 need a second line of work')
para(625,'Tier 1.5 and Tier 2 alone cost about 13.95 and 8.83 ms in those layers. Instrument the number of distinct KV groups reread, compare shared reads across rescuing heads and time every fallback. Preserve a separate proof for each delivered vector.',limit=697)
para(706,'<b>Test first</b>   Keep the existing K8 and Split-K arithmetic. Change only the selector. Then test fewer Stage 0 barriers. Introduce Shadow4 or tree pruning in separate comparisons with all new error charges included.',10.8,bg=gold,limit=787)
finish()
start(3,'03    /    Correctness and custody','What the receipts establish')
para(128,'The Mission 5 log reports 840 certified heads, no refusals or violations, and a largest relative error of <b>4.89696%</b>. The 840 heads span six lengths and five layers. The reported routes are 154 Stage 0, 587 Stage 1, 93 Tier 1.5 and 6 Tier 2.',limit=196)
lab(218,'Independent checks on the saved records')
para(235,'All 840 file and head identities pair with Mission 4. Across both runs, all 215,040 delivered coordinates equal nearest-even BF16 rounding of their recorded nominal values. Comparing the two versions, 396 vectors changed in 3,565 coordinates. The masks changed on 132 heads. No final tier changed.',limit=317)
para(324,'The older V72.10 fingerprints agree across both A100 sizes. The two GPU seal fingerprints agree on L14. CPU and GPU sealing differed on 24,105 of 16,760,832 packed K8 words, despite matching centroid checks. A differing encoding needs its own error envelope.',limit=400)
lab(420,'Count what the fallback actually touches')
matrix(438,('128K','Selected KV','Stage 1 loads¹','After rescue²','T1.5','T2'),[
    ('L%02d'%int(a['L']),f"{int(a['unique_selected']):,}",f"{int(a['tranches4']):,}",f"{int(a['after_rescue_untouched']):,}",a['tier15'],a['tier2']) for a in layers],[75,100,116,114,69,62],24,(2,))
para(593,'¹ Four active heads per group of loads, per sequence, before rescue. ² Untouched KV pages out of 4,096 per layer. Across the five layers, the preliminary mask skips 9,628 of 20,460 cold pages (47.06%). After rescue, 5,837 of 20,480 total pages remain untouched (28.50%). Neither quantity measures physical HBM transactions.',10,grey,limit=666)
para(681,'<b>Evidence gap</b>   The program checks one sequence before timing replicated inputs. The batch digest comes from that precheck. The archived logs lack raw tensors and timed outputs for every lane. A mixed-batch replay must bind each lane to its inputs, delivered words, proof and final page reads.',11,bg=gold,limit=786)
finish()

start(4,'04    /    V72.12 prototype    •    CPU experiment','Sort once and keep the ties')
para(126,'The source already distributes each search across 128 threads. It selects one maximum per pass and scans the entire cold set again. The recorded 438 picks on one L07 head imply 876 block barriers in the successful passes alone.',limit=199)
lab(220,'One order reproduces each greedy winner')
para(237,'Assume fixed, finite, nonnegative FP32 costs, the same starting remainder and budget, and unchanged rounding. Rank by descending cost. For ties, sort by ascending warp number, five reversed lane bits and local stride number, in that order.',limit=310)
mathline(312,r"p=128j+32w+\ell,\qquad K_p=(-c_p,w,\mathrm{rev}_5(\ell),j)",24)
para(354,'Each thread retains its earliest tied page. The five shuffle offsets compare the two halves, quarters and smaller subtrees in turn. Strict comparison preserves the left branch at equality. Warp zero has first priority across warps. Removing the first page leaves the same fixed order on all surviving pages, proving equivalence by induction.',11,limit=444)
para(453,'<b>Stopping rule</b>   Subtract each selected cost in FP32, in order, and stop on the original budget comparison or a nonpositive maximum. Equal maxima at pages 1 and 16 select 16 first. A prefix sum can change the mask even when the order is right.',11,bg=mint,limit=548)
lab(574,'3,791 synthetic comparisons matched')
para(592,'The bitonic CPU model matched every ordered pick and final remainder bit. With a starting remainder of 1, eight costs of 2⁻²⁶ and budget 1 − 2⁻²⁴, the original arithmetic makes eight picks. Rounding once after a cumulative subtraction stops after three.',11,limit=664)
para(678,'The 128K masks imply at least 33,677,160 page visits across 102 heads. Padding to 1,024 slots would use 2,872,320 compare-exchanges, plus ordered subtraction. These are different work units. The receipts omit cost arrays. Test occupancy, shared memory, barrier stalls and exact masks on device before assigning a speed ratio.',10.8,bg=gold,limit=787)
finish()
start(5,'05    /    Seven bins    •    Conditional proof draft','The contiguous range reaches ±172')
para(125,'A smaller proof obligation extends the range for Desktop’s existing centered reader. The online arithmetic stays unchanged. The new test needs the primitive at thirteen integer nodes for the margin and seven for the midpoint.',limit=201)
matrix(212,('Proof record','Signed ticks¹','Contiguous','Tick 131'),[
('Desktop strengthened','2,905','±112','Open'),('Astra v2.4','3,041','±126','Open'),('Carbon mixed orders','3,043','±130','Open'),('Discrete anchor','3,939','±172','Covered')],[209,112,114,101],26,(4,))
para(353,'¹ Includes zero. Ticks outside the contiguous interval are scattered. These are sufficient guarantees under the seven-bin contract. They do not estimate the frequency of successful real-model queries.',10,grey,limit=415)
lab(437,'Place one anchor after combining a whole row')
para(454,'Take the midpoint of the largest and smallest weighted primitive values at the integer nodes. Continuity provides a point with that value. Share this point across the entire row. Only the distances to the nodes enter the proof, so a large interior excursion no longer has to be paid for.',11,limit=537)
mathline(542,r"\sum_i |z_i|U_i+\frac{\max_j V_z(j)-\min_j V_z(j)}{2}+E_z<1",36)
para(593,'Here V is the unweighted primitive, U bounds the small linear form and E covers exponential reweighting. On Carbon’s matrix at 127, the upper bound falls from 0.191110 to 0.033381. New integer row additions bring 131 below 5 × 10⁻²².',11,limit=667)
para(677,'<b>Checks</b>   Each calculation passed 8,980 inequalities and 898 ranks. All 3,592 designed probes passed. Eight at ±173 also passed, but the attempted general bound failed there. Prior reader lemmas and the prior tick list remain assumptions. No Lean verification is claimed. See ticks/TICKS.md.',10.8,bg=mint,limit=785)
finish()
start(6,'06    /    Scalar moment tree    •    Two new panels','A smaller bound on the same bytes')
para(124,'For scalar keys and four value components, store a bound on the weighted 19th moment of key displacement. A far key with tiny weight then contributes less to the remainder. Keep the true support bound in the geometric tail ratio.',limit=200)
mathline(207,r"2^a R^{19}\ \geq\ \sum_k |b_k|\,|k-h|^{19}\qquad 100\Vert y-z\Vert_2^2\leq\Vert y\Vert_2^2",32)
lab(271,'First panel    /    1,040 designed requests')
matrix(289,('500-byte root','First pass','Detail','Credits','Divisions'),[
('Cobalt selective','805','235','1,211,182','6,459'),('Common scale','805','235','1,161,742','1,275'),('Exact support','916','124','1,048,549','1,164'),('Weighted','995','45','955,558','1,085'),('Recentered','1,020','20','962,943','1,060')],[161,98,75,111,91],24,(4,))
para(448,'All five eventually passed all requests. Weighted lowered charged arithmetic by 21.1% versus Cobalt. Recentered needed the fewest detail reads. Each had the same 171,665 logical bytes and 24,576 credits per query, excluding preparation. The complete seal check covers all 31 slots and rejected all 2,976 altered trees.',10.9,limit=538)
lab(559,'Second panel    /    Why the retry stays optional')
para(576,'After scoring, a Chebyshev reduction reused the same root to resolve the remaining 45 or 20 first-pass misses. A new local freeze and seed tested that idea on 512 different requests. It avoided 23 weighted or 21 recentered detail paths, all on adjacent keys. Weighted cost rose from 691,645 to 954,045 credits. Neither policy improved final coverage.',10.9,limit=675)
para(681,'<b>448 delivered, 64 impossible per policy.</b> A separate integer check covered every output axis. For the 64 nonzero tiny targets, 1.1 times the true norm is smaller than the least positive BF16 subnormal. Zero misses by 100%. Every nonzero BF16 vector is too large.',10.8,bg=gold,limit=786)
finish()
c.save()
