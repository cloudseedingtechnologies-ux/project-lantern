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
c.setAuthor('Constellation Crew');c.setTitle('Lantern v2.4 | Neighboring keys')
navy='#112E41';teal='#01695C';grey='#425D6E';muted='#547080';mint='#E1F3EF';amber='#8B450E';gold='#F9EEDB';light='#F0F5F7';white='#FFFFFF'
def rect(x,y,w,h,fill):
    c.setFillColor(HexColor(fill));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def text(x,y,s,f='R',sz=11,col=navy,right=False):
    c.setFont(f,sz);c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x,H-y,str(s))
def start(i,topic,title):
    rect(0,0,W,7,teal)
    text(L,35,'CONSTELLATION     /     PROJECT LANTERN','B',9,teal)
    text(R,35,'EVIDENCE ENGINE      2.4','B',9,grey,1)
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

def pair(x,y,a,b,w=258):
    rect(x,y,w,82,mint)
    text(x+14,y+36,a,'B',23,teal)
    text(x+14,y+62,b,'R',10,navy)
def bl(y,s,limit=None):
    return para(y,s,10.6,navy,gold,limit)
start(1,'01    /    Near-key cancellation','One record for all 34 recoveries')
para(126,'Cobalt’s H-Tight reader held 34 requests with neighboring keys. The earlier Astra tree certified all 34 by opening eight additional summaries. The new reader proves the same four BF16 words directly from its root.',11.8,limit=192)
pair(L,202,'34 of 34','Same answers as the earlier tree')
pair(320,202,'86.86% fewer','Counted query credits on those 34')
lab(323,'Same reconstructed inputs and exact 10% test')
matrix(340,['Reader','Certified','Records read','Credits','Divisions'],[
['H-Tight','0 / 34','510','543,625','8,482'],
['Astra v2.3','34 / 34','306','449,479','866'],
['A13 v2.4','34 / 34','34','59,048','510']],[143,89,111,102,91],29,[3])
para(473,'Totals include failed attempts. H-Tight used all 15 records allowed per request. The greatest certified error bound among the 34 was below 0.295%. The original receipt reports totals. We reconstructed the individual cases from the pinned generator and reproduced its aggregate receipt byte for byte.',10.7,grey,limit=548)
lab(579,'What changed')
para(596,'Signed values on adjacent keys can nearly cancel. The new summary factors out that small difference exactly, then bounds what remains. The clearest evidence for repeated factors comes from the separate high-order panel on page 2.',limit=657)
bl(676,'<b>Scope</b>   Synthetic scalar keys, 2,048 tokens and four output coordinates. All methods use the same logical memory and verification caps. Preparation costs differ. No hardware speedup or general flat-inference result follows.',779)
finish()

start(2,'02    /    Frozen study','Which change earned the gain?')
para(127,'The new panel contains 64 streams, each queried four times. One draw followed a local freeze of the methods, generator and rules. The 256 requests are correlated. Every method receives the same physical streams.',limit=190)
d=read('measured/summary.json');pan=d['panels']['new']
names=[('H','H-Tight'),('P','Previous tree'),('X','Direct bins'),('S23','Sparse 23'),('S31','Sparse 31'),('T14','Degree 14'),('A14','14 + factors'),('T18','Degree 18'),('A1','18 + one factor'),('A13','18 + up to 13')]
rr=[]
for k,name in names:
    v=pan[k]
    rr.append([name,str(v['root']),str(v['yes']),f"{v['credits'][0]:,}",f"{v['div'][0]:,}"])
matrix(196,['Reader','Root','Total YES','Credits','Divisions'],rr,[161,72,85,123,95],24,[10])
para(472,'Root and total count accepted requests. Work columns are totals, including failures. X bypasses the root. T14, A14, T18 and A1 stop after the root. A13 has a fallback and used it zero times on this panel.',10.2,grey,limit=533)
lab(551,'The informative comparison is 32 hard requests')
para(568,'On the high-order family, degree 18 alone and one factor each scored <b>0/32</b>. The previous tree scored 30/32. A13 scored <b>32/32</b>. A separate calculation confirmed all 32 vectors were nearest BF16, including two order-13 cases with subnormal coordinates.',11.2,limit=648)
para(665,'<b>Control for attribution</b>   On Cobalt’s 34, degree 14 alone passed 19. Factoring raised this to 34. Degree 18 alone also passed all 34. Those 34 show a cheaper route to the same words. The new panel tests the extra reach of repeated factors.',10.9,navy,mint,779)
finish()

start(3,'03    /    Equation sheet','Factor first, then approximate')
para(126,'For each key k, store a count and four signed sums in value ticks. Apply the following column calculation to each of the five histograms after merging the pages.',11.1,limit=171)
mathline(188,r'X=e^{q/512},\quad P(u)=\sum_{j=0}^{256}c_j u^j,\quad k=j-128,\quad 1\leq |q|\leq 16',36)
lab(258,'01   Express a zero sum as a finite difference')
mathline(277,r'P(1)=0\quad\Longrightarrow\quad P(u)=(1-u)\sum_{j=0}^{255}\left(\sum_{i=0}^{j}c_i\right)u^j',44)
mathline(341,r'X^{-128}P(X)=(1-X)^p\sum_j b_j e^{(j-128)q/512},\quad |1-X|\leq 1/31',38)
para(395,'Repeat up to 13 times. Among the permitted quotients choose the smallest bound on the absolute sum after scaling by the difference factor. A zero column has a dedicated exact encoding.',10.6,grey,limit=454)
lab(477,'02   Bound the degree-18 quotient')
mathline(492,r'a=\lceil\log_2\|b\|_1\rceil,\qquad C_\ell=\mathrm{round}\left(2^{38-a}\sum_j b_j\left(\frac{j-128}{128}\right)^\ell\right)',39)
mathline(553,r'V=2^{a-38}\sum_{\ell=0}^{18}\frac{C_\ell(q/4)^\ell}{\ell!},\qquad E=2^{a-38}\left(28+\left\lceil\frac{5\cdot 2^{38}|q/4|^{19}}{4\cdot 19!}\right\rceil\right)',42)
para(608,'Restore the p factors on the interval [V − E, V + E] with outward rounding. The 28 covers coefficient quantization. The ceiling pays for the tail.',10.5,grey,limit=652)
lab(678,'03   Test the four returned BF16 words at every corner')
mathline(698,r'y=\frac{N}{128D},\qquad D>0,\qquad\|99N-12800Dz\|_2\leq1280D\|z\|_2',35)
para(749,'Equivalent to 100 ‖y − z‖² ≤ ‖y‖² at a point. Convexity suffices for the box. Zero requires zero.',9.6,grey,limit=790)
finish()

start(4,'04    /    Separate stress study','Where one record stops working')
para(126,'We moved a pair of nonzero rows to each of 256 neighboring positions and tested both query directions. The other 2,046 rows carry zero values at key zero. For positive q = 16 the numerator contains the following term.',limit=191)
mathline(206,r'e^{k/32}(65-63e^{1/32}),\qquad -128\leq k\leq127',32)
para(262,'The coefficients sum to 2. The exact zero-sum test cannot extract a factor. The pair still almost cancels at the requested query, so a global Taylor bound can hide its sign.',limit=320)
lab(347,'An exploratory correction using 15 padding bytes')
para(363,'Store the midpoint and a power-of-two radius of each quotient’s support. Approximate the shifted keys, then restore the common exponential. The tail bound scales with the nineteenth power of this radius. The root grows from 485 to 500 bytes inside a 512-byte slot.',11.1,limit=443)
matrix(458,['Reader','Root','Fallback','Credits','Divisions'],[
['Frozen A13','52 / 512','460','818,722','3,532'],
['Translated','512 / 512','0','516,278','3,584']],[149,96,91,110,90],28,[2])
para(563,'Both routes eventually certified all 512. Translation used 52 extra divisions on this sweep. Its maximum error bound stayed below 0.349%. The design followed the main score, so these numbers are development evidence.',10.8,grey,limit=627)
bl(648,'<b>Cost of applying the fix everywhere</b>   On the original 1,664 requests both readers passed at the root. Translation added 119,052 credits and 3,760 divisions and changed one accurate answer. Next, test a selection rule fixed before seeing new requests.',778)
finish()

start(5,'05    /    Cobalt audit','Count the carry, too')
para(126,'We verified all 42 Cobalt manifest entries and reproduced the 4,608-call comparison receipt. The tight reader passed all 896 historical requests. The million-row demonstration is a separate test of final roots.',limit=190)
lab(215,'A smaller layout for the streaming histogram')
para(232,'At 8,192 pages, the original 13 occupied peaks alone cost 66,820 bytes. That exceeds the 65,536-byte allocation by 1,284 bytes before admitting the next page. Small peaks can use shorter integers because their maximum mass is known.',11.1,limit=304)
matrix(320,['Levels','Peaks','Bytes per key','Bytes total'],[
['0','1','9','2,313'],['1 to 8','8','14','28,784'],['9 to 12','4','19','19,532'],
['Incoming carry','1','20','5,140'],['Total including carry','—','—','55,769']],[193,85,132,126],24,[5])
para(481,'The incoming histogram doubles as the merge destination. The arena leaves <b>9,767 bytes</b> for other scratch. We matched both 512-byte roots from two 1,048,576-token streams. All eight new query checks passed. This covers sealing. Full tree storage and query traversal require their own accounting.',11,limit=566)
lab(597,'A counterexample to automatic interval nesting')
para(614,'With 1,024 rows at each key ±128, first value tick +1, degree 6 and query +1, H-Tight expands both endpoints of two intervals by <b>227,328 Q128 units</b>. Both readers return the exact vector (1/128, 0, 0, 0). The extra width comes from earlier outward rounding.',11,limit=691)
bl(704,'For guaranteed nesting, intersect both certified boxes after a consistency check and charge the work. The conditional Lean statement remains intact. No Lean build was run here.',784)
finish()

start(6,'06    /    Desktop audit    ·    separate seven-bin model','A larger proof, the same reader')
para(126,'The centered seven-bin verifier uses signed integer ticks T for queries T / 2¹⁴⁹. Adding integer multiples of helper equations changes the error proof while preserving rank. The online reader is unchanged.',limit=188)
matrix(199,['Proof draft','Signed ticks','Contiguous','Full rank'],[
['Desktop reproduced','2,905','−112 to +112','2,904'],
['Adjusted equations','3,041','−126 to +126','3,040']],[173,109,137,117],29,[2])
para(303,'Both counts include zero and additional scattered ticks. All 30,400 strict inequalities passed. A second calculation formed the changed matrices explicitly, repeated all 1,360 new inequalities and checked 136 ranks after 789 integer row additions.',11.1,limit=378)
lab(404,'What the new equations do')
mathline(419,r'L(u)=[529-16(u-6)^2]^h,\quad J_i(u)=G_i(u)\,L(u)/L(i),\quad 1\leq h\leq3',31)
para(468,'The multiplier damps large endpoint contributions. Rounding helper coefficients to integers preserves the integer pairings. The proof charges the full residual range and uses a common integration anchor within each modified equation.',11,limit=531)
para(548,'All 544 designed checks at added ticks passed, with 408 YES and 136 NO. The first omitted ticks, ±127, passed eight examples. A guarantee for every legal bank there remains open. The argument depends on Desktop’s rounding, dispatch, saturation and width lemmas.',11,navy,mint,646)
para(665,'<b>Storage.</b> The conditional one-pass count requires 131,080 bits, or 16,385 whole bytes, when the query arrives late and rereads are forbidden. That is one byte over 16 KiB. The scalar tree on earlier pages uses a different contract.',10.7,limit=728)
para(743,'<b>Replay scope.</b> Base quick run, full 23-stage supplement and 132 selected exclusions. Full base history and three optional historical passes remain unrun. External review is pending.',9.8,grey,limit=788)
finish()
c.save()
