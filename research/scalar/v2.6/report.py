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
c.setAuthor('Constellation Crew');c.setTitle('Lantern | Adaptive moments v2.6')
navy='#112E41';teal='#01695C';grey='#425D6E';muted='#547080';mint='#E1F3EF';amber='#8B450E';gold='#F9EEDB';light='#F0F5F7';white='#FFFFFF'
def rect(x,y,w,h,fill):
    c.setFillColor(HexColor(fill));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def text(x,y,s,f='R',sz=11,col=navy,right=False):
    c.setFont(f,sz);c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x,H-y,str(s))
def start(i,topic,title):
    rect(0,0,W,7,teal)
    text(L,35,'CONSTELLATION     /     PROJECT LANTERN','B',9,teal)
    text(R,35,'EVIDENCE ENGINE      2.6','B',9,grey,1)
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
scores={(r['panel'],r['method']):r for r in csv.DictReader(open('Lantern_v26_Scores.csv'))}
def val(p,m,k='credits'):return int(scores[p,m][k])
def pct(p,m):return (1-val(p,m)/val(p,'fixed'))*100
def cost(p,m):return f'{val(p,m):,}'
panels=('fresh','balanced')
start(1,'01    /    Scalar moment tree     •     Study results','Shorter proofs for cancellation')
para(129,'The same 500-byte root can certify an answer after evaluating fewer terms of a polynomial. On two new synthetic tests, choosing the degree separately for each column reduced the total cost of verifying BF16 outputs.',limit=195)
for x,p,cap in [(42,'fresh','PRIMARY   /   1,792 REQUESTS'),(315,'balanced','BALANCED   /   1,280 REQUESTS')]:
    rect(x,198,263,105,mint)
    text(x+14,221,cap,'B',9,teal)
    text(x+14,259,f'{pct(p,"adaptive"):.2f}%','B',27,teal)
    text(x+14,283,'saved by selection alone','R',11)
lab(341,'Verification credits for identical requests')
rows=[]
for m,title in [('legacy','v2.5 weighted'),('shared18','Shared scales'),('fixed','Optimized fixed 18'),('adaptive','Adaptive only'),('radius','All query sizes'),('reuse','Reuse only'),('joint','Adaptive + reuse')]:
    rows.append([title,*[cost(p,m)for p in panels],*['base' if m=='fixed' else f'{pct(p,m):+.2f}%' for p in panels]])
matrix(356,['Reader','Primary','Balanced','Saved A','Saved B'],rows,[168,100,100,84,84],25,(4,7))
para(568,'A and B refer to the primary and balanced draws. Savings use optimized fixed 18 as the baseline. Negative values indicate extra cost.',9.9,grey,limit=613)
para(622,'<b>What stayed fixed</b>   Each reader used the same sealed bytes, 171,665 logical bytes in total, at most 24,576 credits per query and the exact inclusive 10% test on the delivered vector. No accurate delivery was lost.',11,bg=mint,limit=705)
para(716,'The combined reader saved 49.48% and 39.71% against the older v2.5 reader. Shared arithmetic and faster checks explain most of those larger gains. A separate stress test on page 6 measures a further change in the order of verification.',10.6,grey,limit=787)
finish()
start(2,'02    /    Paired comparisons','Where the savings came from')
para(130,'Selection works best when the query is small. At larger magnitudes the reader goes directly to degree 18 after a charged dispatch. Keeping the mass interval during refinement has a different payoff. It helps most when many signed sums cancel.',11.1,limit=203)
lab(226,'Credits saved against fixed 18, by query size')
for i,(name,v) in enumerate([('Primary    |q| ≤ 7',10.62615),('Balanced  |q| ≤ 7',10.51115),('Primary    |q| ≥ 8',-.17315),('Balanced  |q| ≥ 8',-.21742)]):
    y=258+i*27
    text(L,y,name,'R',10.5)
    rect(204,y-11,1,16,grey)
    rect(204+min(v*24,0),y-9,abs(v)*24,11,teal if v>0 else amber)
    text(R,y,f'{v:+.2f}%','B',11,teal if v>0 else amber,1)
para(359,'Selection alone. Positive means fewer credits. Each large query in the balanced panel cost two extra credits. Exact-zero cases exit before dispatch.',10,grey,limit=406)
lab(435,'What the combined reader paid')
matrix(450,['Measure','Primary','Balanced'],[
['Shorter first evaluation','578','489'],
['Full-degree repeats after shortening','16','0'],
['Extra floor divisions over fixed','46','0'],
['Refinements reusing mass','163 of 163','5 of 5'],
['Cheaper / dearer / tied queries','713 / 855 / 224','461 / 819 / 0'],
['Cheaper / dearer / tied streams','384 / 7 / 57','320 / 0 / 0']], [278,130,128],24,(6,))
para(638,'<b>A stream includes four queries.</b> Every balanced stream got cheaper even though 819 individual queries cost more. The combined reader spent just two extra credits on 715 of them. A single small query often paid for the whole stream’s dispatch cost.',10.7,bg=mint,limit=718)
para(731,'Reusing the mass interval saved 62,262 credits on A and 219 on B. The reader still accessed exactly the same summary slots as fixed 18. These savings came from arithmetic.',10.2,grey,limit=789)
finish()
start(3,'03    /    Equation sheet     •     Exact relative limit 1/10','One radius bounds every prefix')
para(126,'For each sealed column, b denotes signed coefficients after exact cancellation factors are removed. A bounds their absolute sum. The stored radius R controls the 19th moment around the integer shift h.',10.9,limit=188)
mathline(196,r'\sum_k |b_k|\,|k-h|^{19}\leq A R^{19},\qquad \sum_k |b_k|\leq A',32)
para(241,'Put mass |bₖ| / A on the displacement and the unused probability at zero. Monotonicity of power means bounds the first omitted term at any lower degree.',10.8,limit=290)
mathline(291,r'\sum_k |b_k|\,|k-h|^p\leq A R^p,\quad 1\leq p\leq 19,\qquad u=|q|R',31)
lab(359,'Choose the degree before testing the answer')
para(373,'For |q| ≤ 7, choose the first listed degree whose tail takes at most one unit, or use 18. The common 28 units cover coefficient rounding. Larger queries use degree 18 directly.',10.7,limit=418)
mathline(426,r'E_m=28+\left\lceil\frac{2^{38}(m+2)\,u^{m+1}}{(m-2)\,512^{m+1}(m+1)!}\right\rceil',41)
matrix(487,['Input u','1–5','6–107','108–372','373–557','558+'],[['Degree m','4','8','12','14','18']],[111,72,82,98,98,75],24,(1,))
lab(567,'Verify the actual four BF16 words')
mathline(583,r'y=\frac{N}{128D},\quad D>0,\qquad100\Vert y-z\Vert_2^2\leq\Vert y\Vert_2^2',32)
mathline(632,r'\Longleftrightarrow\quad\Vert99N-12800Dz\Vert_2\leq1280D\Vert z\Vert_2',25)
para(679,'At either denominator endpoint, pick the farther numerator endpoint per coordinate. Convexity extends the gate to the whole box. A failed short check triggers refinement unless BF16 impossibility is already proved. Zero requires exact zero. The separate referee checks all 32 corners directly.',10.7,bg=mint,limit=784)
finish()
start(4,'04    /    Independent checks','One word changed. Both passed.')
para(128,'An independent calculation rebuilt the target from all 2,048 physical rows. Each accepted vector passed the original squared relative test. An additional high-precision check isolated the only changed vector for adaptive and joint in the two new panels.',11,limit=189)
rect(L,204,T,126,navy)
text(L+14,227,'BALANCED    /    THREEWAY    /    STREAM 167    /    QUERY 668    /    q = +2','B',9,'#9DE2D1')
for i,(method,bits,err) in enumerate([('Fixed 18','2f82','0.170501%'),('Adaptive + reuse','2f83','0.174603%')]):
    y=260+i*27
    text(L+14,y,method,'B',10.7,white)
    for j,word in enumerate(['af96','afdf',bits,'afa5']):
        text(L+178+47*j,y,word,'B',11.5,white if j!=2 else '#FFD68D')
    text(R-16,y,err,'B',11,white,1)
text(L+14,313,'Fixed 18 returned the nearest word to the true third coordinate.','R',10,'#C4DADF')
lab(368,'Accuracy and evidence across all readers')
matrix(384,['Measure','Primary','Balanced'],[
['Requests per reader','1,792','1,280'],
['Certified deliveries','1,680','1,280'],
['Included exact zeros','224','0'],
['Proven impossible in BF16','112','0'],
['Worst relative error, upper bound','1.523%','5.951%'],
['Scalar intervals checked','70,150','51,405'],
['Box corners checked','448,960','328,992']], [275,130,131],25,(2,))
para(601,'The 112 exclusions have nonzero targets too small for any BF16 vector at 10%. A zero answer would have 100% relative error. The referee checks the BF16 lattice separately. The extra all-query radius control changed one primary vector too.',10.7,limit=667)
para(682,'<b>Independent arithmetic</b>   The referee uses a degree-96 exponential expansion, seven squarings and directed 768-bit bounds. It separately tests the rounding of the proposed midpoint, box containment and final delivery. The changed word also has a 176-digit review in change.json.',10.5,bg=mint,limit=785)
finish()
start(5,'05    /    Cost limits and follow-up','Why retrying can get expensive')
para(128,'<b>Joint saved the most total work in A and B.</b> Fixed 18 with denominator reuse had the lowest peak in both. Reuse alone never raised the cost of a request on either new panel.',11.3,bg=mint,limit=216)
lab(242,'Primary draw   /   verification credits per request')
matrix(258,['Reader','Median','P95','P99','Peak','Divisions¹'],[[title,*[f'{val("fresh",m,k):,}'for k in ('p50','p95','p99','peak','div')]] for title,m in [('Fixed 18','fixed'),('Adaptive','adaptive'),('Reuse','reuse'),('Joint','joint')]],[128,78,73,73,76,108],25,(3,4))
para(395,'¹ Total floor divisions on the panel. Query 1,780 at q = +6 cost 3,033 credits with joint and 2,735 with fixed. It paid for a full-degree retry. Both stayed below the 24,576 cap.',10,grey,limit=442)
lab(468,'Checks that limit the claim')
para(482,'<b>Memory.</b> The same 31 records, raw rows, Q128 table, descriptor and 64 KiB scratch fit 171,665 logical bytes. Counts for the possible mass rebuild fit existing scratch. The budget excludes interpreter, logging and test equipment.',10.7,limit=546)
para(556,'<b>Reproducibility.</b> Local method and generator files were hashed before each seed. The balanced test followed inspection of the first results. The two draws have disjoint streams. All 3,984 earlier requests were checked separately, with a corrected historical division-column join documented in README.md.',10.7,limit=629)
para(640,'<b>Timing.</b> One instrumented Python pass showed a slightly longer total time for selection alone on the primary draw. Verification credits measure numerical work. Real-model latency and memory traffic need independent measurement.',10.7,limit=699)
para(712,'<b>Two further draws</b>   All 16 retries occurred at query magnitudes 6 and 7. The next two tests concentrate on 4 through 7 to compare an earlier cutoff with a different order of verification.',10.6,bg=gold,limit=787)
finish()
start(6,'06    /    Two separate stress tests    •    Magnitudes 4–7','Verify the signed sums first')
para(131,'<b>Test C · 1,024 new requests.</b> Lowering the cutoff from 7 to 5 reduced full-degree retries from 121 to 68. Fixed 18 with denominator reuse still won. All 121 original retries needed the detailed signed sums anyway.',11.2,limit=195)
para(205,'<b>Test D · 1,024 further requests.</b> We froze a different order. After a failed short check, tighten the signed sums using the current mass interval. Rebuild the mass if necessary. Keep the full degree as a final fallback. All four readers saw the same new rows.',11.2,bg=mint,limit=306)
lab(329,'D   /   Same 1,024 BF16 answers, same 2,280 summary visits')
ov=read('order/order.json')['all']
matrix(347,['Reader','Credits','P95','Peak','Retries','Divisions'],
    [[title,*[f'{ov[m][k]:,}' for k in ('credits','p95','peak','repeats','div')]]for title,m in [('Fixed 18','fixed'),('Fixed + reuse','reuse'),('Adaptive + reuse','joint'),('Signed sums first','late')]],
    [145,95,61,69,78,88],26,(4,),9.7)
para(492,'The reordered reader saved <b>12.03%</b> against fixed 18, <b>6.32%</b> against fixed with reuse and <b>8.69%</b> against the previous adaptive order. Delaying the repeat eliminated 309 divisions relative to that order. No request reached the last fallback.',10.9,limit=560)
lab(588,'What changed in the earlier tests')
para(604,'In retrospective replays, the new order saved 8.14%, 4.37% and 11.65% against fixed 18 on A, B and C. It preserved all previous adaptive words. These are development comparisons. Only D tested this order on unseen data.',10.7,limit=670)
para(685,'<b>Next test</b>   Seek inputs where a full-degree retry at the root would already succeed. On those requests this order can open eight avoidable records. Keep the same 10% limit and charge both arithmetic and record reads before considering a wider rollout.',10.6,bg=gold,limit=786)
finish()
c.save()

