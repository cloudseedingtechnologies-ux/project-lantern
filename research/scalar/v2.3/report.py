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
c.setAuthor('Constellation Crew');c.setTitle('Lantern v2.3 | Cross-page cancellation')
navy='#112E41';teal='#01695C';grey='#425D6E';muted='#547080';mint='#E1F3EF';amber='#8B450E';gold='#F9EEDB';light='#F0F5F7';white='#FFFFFF'
def rect(x,y,w,h,fill):
    c.setFillColor(HexColor(fill));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def text(x,y,s,f='R',sz=11,col=navy,right=False):
    c.setFont(f,sz);c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x,H-y,str(s))
def start(i,topic,title):
    rect(0,0,W,7,teal)
    text(L,35,'CONSTELLATION     /     PROJECT LANTERN','B',9,teal)
    text(R,35,'EVIDENCE ENGINE      2.3','B',9,grey,1)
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

D=read('summary.json')
F=D['panels']['fresh']
S=read('extension.json')['sparse']
assert D['target']['yes']==50 and D['panels']['confirm']['GP']==dict(kept=78,gained=50)
assert F['P']['stage']=={'detail':44,'root':212} and S['all']['kept_G']==997
def tiles(y,arr):
    for j,(s,t) in enumerate(arr):
        x=L+182*j;rect(x,y,172,76,light)
        text(x+12,y+33,s,'B',22,teal)
        text(x+12,y+57,t,'R',9.2,grey)
def note(y,s,limit=783):para(y,s,10.5,grey,limit=limit)
start(1,'01   /   Matched recovery','All 50 refusals recovered')
para(123,'The new tree certified every previously refused answer from its first 512-byte record. It also kept every earlier success on the same 128 requests, down to the last BF16 bit.',12,bg=mint,limit=207)
tiles(219,[('32 / 32','Exact zeros recovered'),('18 / 18','Small signals recovered'),('78 / 78','Earlier vectors unchanged')])
lab(332,'What changed when the pages were far apart')
para(347,'The old reader bounded each page’s uncertainty before adding the pages. Equal and opposite values could cancel in the answer while both uncertainty charges survived. Now we first sum values at exactly equal keys across the entire stream. Only the remaining signed sum incurs a charge. The denominator keeps every row.',11.1,limit=429)
lab(454,'Certified deliveries at the exact 10% limit')
rows=[]
for p,label in [('confirm','Original target'),('primary','Earlier primary'),('stress','Earlier stress'),('fresh','Fresh challenge')]:
    c0=D['panels'][p]
    rows.append([label,str(c0['P']['n'])]+[str(c0[x]['yes'])for x in 'GPX']+[str(c0['P']['stage'].get('detail',0))])
matrix(472,['Panel','Requests','G   Local','P   Tree','X   Direct','P detail'],rows,[148,78,80,72,84,74],27,(1,4))
para(630,'<b>P and X tied on coverage.</b> On the fresh challenge P spent 390,695 numerical credits against 1,953,269 for X. X offered tighter worst-case error bounds. Both stayed within the fixed resource limits.',11.2,limit=701)
note(708,'The 50 are a subset of the original 128. Each panel contains four correlated queries per stream. This CPU study uses 2,048 rows, 257 possible scalar keys and four value coordinates. No accuracy or speed claim for a deployed model follows.')
finish()
start(2,'02   /   Mergeable summaries','Cancel first, bound the remainder')
para(125,'Two rows with the same key have identical exponential weights. Combining +128 and −127 into +1 before bounding the numerator preserves that fact. Treating their errors separately can charge 255 ticks instead of one.',11.7,limit=195)
lab(220,'The same 31 slots, rearranged by key')
for i,(num,s,sub) in enumerate([('16','Two chronological halves','Eight ranges per half record exact counts and four signed sums per key.'),('8','Pair matching ranges','Add both halves before taking absolute values. Keep zero-sum counts.'),('6','Combine disjoint ranges','Four moment records feed two parents, using degree six or seven.'),('1','Try the Newton root','If its proof fails, read the eight merged key records and try once more.')]):
    y=239+64*i
    rect(L,y,57,55,navy if i!=3 else teal)
    c.setFillColor(HexColor(white))
    c.setFont('B',18);c.drawCentredString(L+28.5,H-y-34,num)
    rect(L+57,y,T-57,55,light if i!=3 else mint)
    text(L+70,y+21,s,'B',11.6)
    text(L+70,y+40,sub,'R',10,grey)
lab(525,'Charges for the original 128 requests')
a=D['panels']['confirm']
matrix(542,['Reader','Credits','Divisions','Slots read','Gates','Raw pages'],
    [[name]+[f"{a[m][key][0]:,}" for key in ('cost','div','visits','gates','pages')]for name,m in [('G   Local','G'),('P   Tree','P'),('X   Direct','X')]],
    [125,95,84,82,66,84],26,(2,))
para(665,'<b>Peak per recovered request</b> was 1,448 credits, 19 divisions, one record, one proof and zero raw pages. G exhausted its traversal limits. All methods reserved 171,665 logical bytes including raw storage, table, descriptor, summaries and scratch.',10.9,limit=735)
note(742,'These counts exclude sealing, decoding, logging and the independent audit. The slot budget measures logical storage. Python process memory and physical GPU traffic are separate questions.')
finish()
start(3,'03   /   One frozen draw','Where extra detail earns its cost')
para(124,'The fresh panel has 64 ordered streams, 48 row multisets and 256 requests. The matched pairs move opposite rows one, two, four or eight pages apart. For all 64 matched queries, moving the rows preserved the root, answer and cost under P.',11.3,limit=193)
lab(214,'Eight test families, 32 requests each')
rows=[]
for key,label in [('zero_same','Zero · together'),('zero_split','Zero · separated'),('signal_same','Signal · together'),('signal_split','Signal · separated'),('neighbor','One key tick apart'),('difference','Alternating sums'),('cold','Low-weight signal'),('mass','One occupied key')]:
    a=F['families'][key]
    rows.append([label,str(a['G']['yes']),str(a['P']['stage'].get('root',0)),str(a['P']['stage'].get('detail',0))]+[f"{a[m]['cost'][0]:,}" for m in 'PX'])
matrix(230,['Family','G yes','P root','P detail','P credits','X credits'],rows,[160,55,65,70,92,94],25,(2,6))
para(470,'All 32 alternating sums needed detail. So did 12 low-weight signals. Direct evaluation was cheaper on both families and on the single-key controls. With all 257 keys active, the moment root usually avoided a full scan.',11,limit=542)
lab(565,'An accurate answer can differ from a tighter one')
para(583,'On the original signal_split_04 stream at query −16, P returned word <b>0x3499</b> with a relative error bound of 6.2497%. X returned <b>0x3490</b> with a bound below 0.00032%. Both cleared 10%. Their costs were 1,343 and 11,561 credits. The remaining three coordinates were zero.',11,bg=gold,limit=689)
note(702,'Across the 50 recoveries P and X differed on six vectors. On the fresh draw P changed four earlier successes, all low-weight signals. On that panel P’s maximum bound was below 4.379%, compared with 0.307% for X. The rule certifies the delivered vector without requiring the nearest vector.')
finish()

start(4,'04   /   Equation sheet','The certificate in six steps')
def eq(y,head,s,formula,v=28):
    text(L,y,head,'B',11.5,teal)
    para(y+10,s,10.4,limit=y+44)
    mathline(y+51,formula,v)
eq(138,'1    Merge by exact key before taking absolute values.',
   'The query tick q is nonzero with magnitude at most 16. Each count and signed sum is additive. The denominator includes every row, even after exact cancellation.',
   r'S_k=\sum_{i:k_i=k}v_i,\quad w_k=e^{qk/512},\quad (D,N)=\sum_k w_k(n_k,S_k),\quad y=\frac{N}{128D}')
eq(242,'2    Both signed remainder buckets shrink by the same amount.',
   'For one coordinate, let s be a signed value sum on page p at key k. The Newton remainder uses the product over all knots. The count column is unchanged.',
   r'\Delta=\frac{1}{2}\sum_k|\phi(k)|\left(\sum_p|s_{pk}|-\left|\sum_p s_{pk}\right|\right)\geq 0,\quad\phi(k)=\prod_{j=0}^m(k-g_j)',35)
eq(351,'3    Check the four delivered BF16 words with D strictly positive.',
   'The right test is equivalent by completing the square. The difference of its two sides is convex, so 32 corners suffice for a rectangular enclosure.',
   r'100\Vert y-z\Vert^2\leq\Vert y\Vert^2\quad\Longleftrightarrow\quad\Vert99N-12800Dz\Vert\leq1280D\Vert z\Vert')
eq(450,'4    Bound the direct Q128 enclosure for a nonzero numerator.',
   'Use absolute values coordinate by coordinate. Every box quotient lies within η times the true norm of the target. A zero vector of signed sums at every key gives an exact zero box.',
   r'\kappa=\frac{\Vert\sum_k w_k |S_k|\Vert}{\Vert N\Vert},\quad d=55\cdot2^{-128},\quad \eta=\frac{(\kappa+1)d}{1-d}',32)
eq(560,'5    Include rounding and both displacements.',
   'For κ at most 2⁹⁹ the target norm exceeds 2⁻¹²⁹. The proof accounts for both the midpoint proposal and every target in the box. The additive term covers four subnormal half-steps.',
   r'\frac{2\eta+(1+\eta)/256+2^{-133}/\Vert y\Vert}{1-\eta}<\frac{1}{15}<\frac{1}{10}',35)
eq(673,'6    Alternating binomial rows admit a stronger direct guarantee.',
   'For order p from 1 to 11, the nonzero coordinates round in the normal BF16 range. The query split and first midpoint bound in ADDENDUM.md yield a strict 1/256 guarantee.',
   r'h=\frac{|e^{q/512}-1|}{e^{q/512}+1},\quad\kappa=h^{-p},\quad \Vert y\Vert=\frac{h^p\Vert v\Vert}{128},\quad B_{\rm direct}<\frac{1}{256}',32)
finish()
start(5,'05   /   Exploratory follow-up','When the whole list fits')
para(123,'A single slot fits up to 31 explicit keys with their counts and four signed sums. For those streams the experimental reader S tries the list first. If it fails, it can still check the original moment root from slot two.',11.6,bg=mint,limit=211)
lab(235,'Follow-up on the same 1,152 requests')
matrix(252,['Layout','Delivered','Credits','Divisions','Slots','Peak credits'],
 [['P   Moments first','1,152','1,698,434','22,293','1,576','9,208'],
  ['S   Sparse first','1,152','1,475,012','18,345','1,160','9,209']],
 [146,77,89,71,57,96],28,(2,))
para(353,'S saved 13.15% of credits overall and kept all 997 G successes byte for byte. It spent one extra comparison on each of the 128 original target requests. Four cold signals changed from P back to G. This was a retrospective test after inspecting P and X.',11,limit=432)
lab(457,'Physical capacity and cost favor different cutoffs')
para(472,'A separate 576-query diagnostic varied the occupied key count from 1 to 36. Each count had 16 queries with exact zero or constant outputs. All answers matched. Positive savings favor the compact list.',10.9,limit=536)
matrix(544,['Occupied keys','21','22','23','24','25','31','32'],
       [['P − S credits','+1,460','+760','+64','−648','−1,356','−5,568','−16']],
       [136,60,50,50,50,64,64,62],26,(1,),9.7)
para(615,'The compact route won on total credits through 23 occupied keys. At 24 the moment root cost less. At 32 the list could no longer fit, so S ran P plus one comparison per request.',11,limit=688)
para(690,'<b>Next test</b> — Freeze the 23-key and 31-key variants and compare them on new mixed-sign inputs around the crossover. Include cases that defeat a root proof and charge all preparation and branch costs.',10.6,bg=gold,limit=781)
finish()
start(6,'06   /   Connecting the two experiments','What Cobalt’s receipts support')
para(125,'We verified the V72.8 archive and reconstructed the byte arithmetic from its tables. The 626-head study suggests a valuable design principle. Request the next level of detail only when the previous level cannot certify an answer.',11.5,limit=202)
lab(222,'Modeled bytes across all heads and the 32K subgroup')
matrix(239,['Policy','All heads','Saved','32K subgroup','Saved'],
    [['Dense','2,130,298,880','—','822,183,936','—'],
     ['Fixed K8','1,024,003,968','51.93%','352,161,792','57.17%'],
     ['Progressive','770,166,656','63.85%','259,493,888','68.44%']],
    [136,122,70,138,70],28,(3,))
para(371,'<b>Why another control matters.</b> Fixed K8 charged a raw key read with each value read. The progressive method can open values alone. If fixed K8 could omit every raw key read at the same value count, the overall gap would shrink from 11.916 to 0.984 percentage points. This sensitivity calculation has no certificate.',11,bg=gold,limit=475)
lab(502,'A matched test for Cobalt and Desktop')
para(518,'Compare fixed K8 → values → raw keys as needed with progressive K4 → K8 → values → raw keys as needed. Use identical inputs and the same packed layout. Save per-head masks, final words, escalation reasons and complete error budgets. Charge preparation separately and report measured traffic and time.',10.9,limit=607)
para(617,'The current 32K totals imply 5,186 value reads, yet allow 2,484 different combinations of promotions and raw-key reads. The archive lacks the original input tensors and per-head words. Its diagnostic comparison adds 10⁻⁸ to the threshold. Our numerical results use exactly 1/10 throughout.',10.9,limit=699)
note(715,'The data here are synthetic or archived. No native execution, GPU profiling or external observation took place. Real V72 remains on HOLD. The complete reproducible package includes the proof, controls, both accounting models and replay instructions.')
finish()
c.save()

