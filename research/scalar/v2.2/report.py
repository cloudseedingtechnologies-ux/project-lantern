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
D,S,X=read('primary/results.json'),read('stress/results.json'),read('audit.json')
W=620;H=840;L=42;R=578;T=R-L
c=Canvas(str(target),pagesize=(W,H),invariant=1)
c.setAuthor('Constellation Crew');c.setTitle('Lantern v2.2 | When page order changes the proof')
navy='#112E41';teal='#01695C';grey='#425D6E';muted='#547080';mint='#E1F3EF';amber='#8B450E';gold='#F9EEDB';light='#F0F5F7';white='#FFFFFF'
def rect(x,y,w,h,fill):
    c.setFillColor(HexColor(fill));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def text(x,y,s,f='R',sz=11,col=navy,right=False):
    c.setFont(f,sz);c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x,H-y,str(s))
def start(i,topic,title):
    rect(0,0,W,7,teal)
    text(L,35,'CONSTELLATION     /     PROJECT LANTERN','B',9,teal)
    text(R,35,'EVIDENCE ENGINE      2.2','B',9,grey,1)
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
names={'A':'A   Box + covariance','B':'B   Mixed moments','C':'C   Local histogram','B0':'B0   Global remainder','A2':'A2   Two key signs','G':'G   Grouped moments'}
start(1,'01   /   Outcome','When page order changes the proof')
para(124,'<b>The mixed-moment tree won both comparisons.</b> It certified all 384 primary requests from one root summary. A harder cancellation panel forced it to open pages and exposed 147 unresolved cases.',12,bg=mint,limit=209)
lab(235,'Certified deliveries out of 384 requests per panel')
for j,(obj,caption) in enumerate([(D,'Primary draw'),(S,'Cancellation challenge')]):
    y=259+123*j
    text(L,y,caption,'B',10.6,grey)
    for i,a in enumerate('ABC'):
        n=obj['overall'][a]['yes'];top=y+11+26*i
        text(L,top+11,names[a],'B' if a=='B' else 'R',10.9)
        rect(204,top,297,13,light);rect(204,top,297*n/384,13,teal if a=='B' else '#7895A4')
        text(R,top+11,n,'B',11,navy,1)
para(489,'Every delivery was checked against the physical rows at the exact inclusive 1/10 limit. A hold means the reader did not establish a certificate within budget. It says nothing about mathematical impossibility.',limit=549)
lab(573,'A follow-up repair recovered 138 of the 147 holds')
para(588,'When equal keys share a page, combine their signed values before estimating interpolation error. That change raised stress coverage from 237 to 375 while preserving all prior passes. It used the identical stored layout and query checker.',limit=659)
para(667,'<b>The limit showed up on fresh data.</b> The repair certified 64/64 with cancelling pairs together and 14/64 with the same pairs eight pages apart. This is evidence for a local improvement on synthetic inputs. General flat inference remains open.',11.6,bg=gold,limit=784)
finish()
start(2,'02   /   Same allowance','What each reader could spend')
para(125,'Each stream contains 2,048 tokens in sixteen 128-token pages. One key and four signed values use integer ticks of 1/128. Four queries reuse each tree. There are 96 ordered streams in 12 matched generation blocks per main panel.',limit=196)
matrix(200,['Resource','Limit per reader','What counts'],[
['Summary tree','15,872 bytes','31 slots of 512 bytes including padding'],
['Raw store','20,480 bytes','Five signed 16-bit fields per token'],
['Lookup table','69,649 bytes','4,097 directed Q128 floors of 17 bytes'],
['Descriptor and work','65,664 bytes','128 bytes and 1,024 logical 512-bit slots'],
['Visits and gates','15 / 2 / 10','Summaries, raw pages, proof attempts'],
['Numerical work','24,576 credits','Per query, including failed attempts']], [135,116,285],h=26,hi=(6,),size=10)
lab(409,'Same bytes, different information')
para(424,'<b>A</b> stores key and value extrema plus all raw first and second moments. The reader uses a secant, a tangent and covariance bounds. It is a scalar interpretation of the tree proposal. The native GPU implementation was outside the experiment.',limit=485)
para(489,'<b>B</b> stores moments in a Newton basis on seven or eight fixed knots plus the positive and negative parts of the next product. <b>C</b> bins each key locally and includes a first-order correction, squared displacements and value extrema. Both allow irregular keys.',limit=561)
lab(584,'Costs that change the interpretation')
para(599,'The meter counts a multiply as 2, division as 8, a square root as 64, and a lookup as 4. Wide intermediates carry extra charges. Packing, sealing and the independent audit are separate. This is a logical budget. Timing, host memory and GPU traffic are different measures.',limit=682)
para(690,'<b>Sealing costs more for B.</b> In the primary instrumented CPU run, median build times per stream were 4.06 ms for A, 15.45 ms for B and 8.65 ms for C. Same resident data and one worker per run. These single-run timings cannot establish a hardware speedup.',10.8,bg=gold,limit=790)
finish()
start(3,'03   /   Process','Where the certificates came from')
def funnel(obj):
    rows=[]
    for a in ('A','B','C','A2','B0'):
        t=obj['overall'][a]
        rows.append([names[a],t['root'],t['split'],t['open_win'],t['yes'],384-t['yes'],t['structural']])
    return rows
head=['Reader','Root','Split','Open','Total','Hold','No tariff']
lab(144,'Primary draw')
matrix(159,head,funnel(D),[162,53,54,57,58,64,88],24,(2,),10.3)
lab(335,'Separate cancellation challenge')
matrix(351,head,funnel(S),[162,53,54,57,58,64,88],24,(2,),10.3)
para(513,'Root, split and open name the last action producing a certificate. The final column removes the arithmetic cap while keeping the same limits on visits, pages and attempts. All figures are request counts.',10.9,grey,limit=573)
lab(594,'Why B improved')
para(609,'The B0 control used the same moments with the maximum and minimum derivative over the entire domain. Evaluating the interpolation remainder at its two endpoints instead gained 40 primary deliveries and 13 net stress deliveries. A2 spent spare bytes on separate negative and nonnegative key summaries.',limit=693)
para(700,'<b>A win for A.</b> On the extreme-knot family, A certified 48/48 while B certified 40/48. On the smooth family, A passed 32/48 in page order and 10/48 after the identical rows were shuffled. Neither reader dominates everywhere.',11,bg=mint,limit=790)
finish()
start(4,'04   /   Repair','Cancel first, then bound the error')
para(124,'A pair of rows with the same key has exactly the same exponential weight. Their values can cancel perfectly. Summing separate error magnitudes first can lose that fact. The G repair groups equal keys within each page before splitting the residual by sign.',limit=193)
lab(213,'Stress cases revisited after the discovery')
mat=[]
for f,label in [('one','One perturbed page'),('one_spread','Same rows dispersed'),('two','Two perturbed pages'),('two_spread','Same rows dispersed'),('three','Three perturbed pages'),('all','All pages perturbed'),('zero','Exact zero'),('edge','Extreme grid knot')]:
    t=S['by_family'][f]
    mat.append([label,t['A']['yes'],t['B']['yes'],t['C']['yes'],X['stress_extension']['methods']['G']['groups'][f]])
matrix(227,['48 cases per row','A','B','C','G'],mat,[220,79,79,79,79],22,(7,),10.5)
lab(454,'Fresh confirmation with the same checker')
matrix(469,['32 cases per row','A','B','C','G'],[[label]+[X['confirm_extension']['methods'][a]['groups'][f] for a in 'ABCG']for f,label in [('signal_same','Small signal, together'),('signal_split','Small signal, separated'),('zero_same','Exact zero, together'),('zero_split','Exact zero, separated')]], [220,79,79,79,79],23,(1,3),10.4)
para(600,'The new draw used 16 underlying constructions in two orders and four queries each. B certified 26/128. G retained every one and added 52. The largest verified relative error among G’s delivered answers was below 6.25%.',limit=665)
para(678,'<b>Next test.</b> Keep a small state for equal keys across neighboring pages. Charge its bytes, updates and merges. Compare against G on new page separations and on keys one tick apart. A near match needs a residual proof of its own.',11.2,bg=gold,limit=785)
finish()
start(5,'05   /   Equation sheet','Why two endpoints are enough')
para(123,'For a key tick k and query tick q, let f(k) be the exponential weight. Let v be the vector in integer value ticks. The output z is the actual four-word BF16 vector.',11,limit=174)
mathline(174,r'f(k)=e^{qk/512},\qquad (D,N)=\sum_i f(k_i)(1,v_i),\qquad y=\frac{N}{128D}',32)
lab(234,'Interpolate at m + 1 equally spaced knots')
mathline(246,r'g_j=16(2j-m),\quad P_j(k)=\prod_{b<j}(k-g_b),\quad p(k)=\sum_{j=0}^{m}\frac{\Delta^j f(g_0)}{32^j j!}P_j(k)',34)
mathline(293,r'F(k)=\frac{f(k)-p(k)}{P_{m+1}(k)},\qquad F(b)-F(a)=(b-a)[g_0,\ldots,g_m,a,b]f',31)
para(339,'The last divided difference has the sign of q raised to the power m + 2 by repeated application of Rolle’s theorem. Hence F is monotone. Its two outward endpoint values at −128 and 128 give a global enclosure [L, U]. At each knot the error vanishes.',11,limit=409)
lab(430,'Aggregate equal keys within a page')
mathline(443,r'u_i=P_{m+1}(k_i)(1,v_i),\quad R^\pm=\sum_i[\pm u_i]_+,\quad \widetilde R^\pm=\sum_J\left[\pm\sum_{i\in J}u_i\right]_+',34)
mathline(490,r't=R^+-\widetilde R^+=R^--\widetilde R^-\geq 0,\quad [a,b]\longrightarrow [a+t(U-L),b-t(U-L)]',24)
para(532,'Each J is a page and key pair. The net sum stays fixed. Each side of the residual interval contracts by t times the width of the coefficient interval, coordinate by coordinate.',11,limit=598)
lab(623,'Check the delivered vector at the exact 10% limit')
mathline(644,r'\sum_{h=1}^4 \max_{a\in\{l_h,u_h\}} (99a-12800\,d\,z_h)^2\ \leq\ 100(128d)^2\sum_{h=1}^4 z_h^2',39)
para(708,'Require a strictly positive lower denominator. Apply this inequality at both denominator endpoints d. Convexity covers all intermediate d and numerator coordinates. The test uses the rounded output directly and includes equality.',11,bg=mint,limit=790)
finish()
start(6,'06   /   Reproduction','What survived independent checks')
lab(143,'Cost per request including failed paths')
rows=[]
for panel,tag in [(D,'Primary'),(S,'Stress')]:
    for a in 'ABC':
        e=panel['overall'][a]
        rows.append([tag+'   '+a]+[f"{e[k]/384:,.1f}" for k in ('cost','div','bytes','with_dense_cost')])
matrix(158,['Reader','Credits','Divisions','Read bytes','With dense'],rows,[109,101,103,111,112],24,(2,5),10.4)
para(340,'Read bytes include padded summaries and raw pages, with lookup traffic listed separately in the CSV. The last column is credits after a fresh dense pass on each hold. Dense completion reached 384/384 on the first panel and 336/384 on the second. Its interval reader also held on all 48 exact zeros.',10.8,grey,limit=429)
lab(453,'What was verified')
para(468,'An independent implementation rebuilt 768 tree digests and a separate review rebuilt 224 grouped trees. The numerical referee checked all 25,271 recorded intervals including extra diagnostics and dense passes. The original squared-error test agreed across 805,088 individual corners. No inaccurate certified output was found.',11,limit=548)
para(559,'A diagnostic counter initially stopped the first attempt. A later review found one three-argument maximum undercharged in A and A2. Corrected charges changed no decisions. Original records and both replay routes are preserved.',11,limit=626)
lab(653,'Scope and reproducibility')
para(668,'Use the portable archive and README for the three seeds, code, proof details, controls, raw rows and offline replay. Generators are shared. The synthetic inputs, repeated queries and matched layouts are correlated. No model capture, GPU run, external custody or formal proof is claimed.',11.1,bg=mint,limit=780)
finish();c.save()
