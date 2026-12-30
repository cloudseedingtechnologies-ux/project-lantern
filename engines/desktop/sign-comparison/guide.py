"""Regenerate the private research brief with ReportLab and vector math glyphs."""
import os,sys,math,csv,json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import matplotlib as mpl
mpl.use('Agg')
from matplotlib.textpath import TextPath
from matplotlib.path import Path as MPath
os.umask(0o077)
root=Path(__file__).resolve().parent
target=Path(sys.argv[1])
if target.exists():raise FileExistsError(target)
read=lambda p:json.loads((root/p).read_bytes())
fonts='/usr/share/fonts/truetype/'
for key,f in [('OS','open-sans/OpenSans-Regular'),('SB','open-sans/OpenSans-Semibold'),
      ('BD','open-sans/OpenSans-Bold'),('Ser','noto/NotoSerif-Regular'),('Bold','noto/NotoSerif-Bold')]:
    pdfmetrics.registerFont(TTFont(key,fonts+f+'.ttf'))
mpl.rcParams['mathtext.fontset']='stix'
W,H=612,792
C=canvas.Canvas(str(target),pagesize=(W,H),invariant=True,pageCompression=1)
C.setTitle('Lantern | A second proof for seven bins')
C.setAuthor('Constellation Crew / Codex Desktop')
C.setCreator('Codex Desktop / Project Lantern')
C.setSubject('Evidence and limitations for a numerical verifier for seven-bin attention')
paper='#FCFBF7';ink='#182D3D';grey='#475D69';quiet='#5B6F75';line='#C9D5D4'
teal='#006C67';tint='#E4F1EC';amber='#99511E';sand='#F5EBDF';navy='#224458'
def fill(col):C.setFillColor(HexColor(col))
def stroke(col,width=.6):C.setStrokeColor(HexColor(col));C.setLineWidth(width)
def box(x,y,w,h,col):
    fill(col);C.rect(x,H-y-h,w,h,fill=1,stroke=0)
def rule(x,y,x2,y2=None,col=line,w=.6):
    stroke(col,w);C.line(x,H-y,x2,H-(y2 if y2 is not None else y))
def dot(x,y,r,col):
    fill(col);C.circle(x,H-y,r,stroke=0,fill=1)
def text(x,y,s,size=10,font='OS',col=ink,align='l',limit=538):
    width=pdfmetrics.stringWidth(s,font,size)
    if width>limit+.01:raise ValueError((s,width,limit))
    dx={'l':0,'r':-width,'c':-width/2}[align]
    assert x+dx>=25 and x+dx+width<=W-25 and 15<y<H-12,(s,width,x,y)
    C.setFont(font,size);fill(col);C.drawString(x+dx,H-y,s)
def para(x,y,w,s,size=10.3,dy=15,col=grey,font='OS',maxlines=6):
    rows=[];current=''
    for token in s.split():
        new=(current+' '+token).strip()
        if pdfmetrics.stringWidth(new,font,size)>w and current:rows.append(current);current=token
        else:current=new
    if current:rows.append(current)
    if len(rows)>maxlines:raise ValueError((y,rows))
    for j,r in enumerate(rows):text(x,y+dy*j,r,size,font,col,limit=w)
    return y+dy*len(rows)
def mathline(y,source,size=16,x=306,width=512,col=ink,maxh=36):
    tp=TextPath((0,0),'$'+source+'$',size=size,usetex=False)
    bounds=tp.get_extents()
    ratio=min(width/bounds.width,maxh/bounds.height,1)
    if ratio<.68:raise ValueError(('equation too small',ratio,source))
    C.saveState();C.translate(x,H-y);C.scale(ratio,ratio)
    C.translate(-(bounds.x0+bounds.x1)/2,-(bounds.y0+bounds.y1)/2)
    pen=C.beginPath()
    for coords,code in tp.iter_segments(curves=True,simplify=False):
        if code==MPath.MOVETO:pen.moveTo(*coords);px,py=coords
        elif code==MPath.LINETO:pen.lineTo(*coords);px,py=coords
        elif code==MPath.CURVE3:
            qx,qy,xx,yy=coords
            pen.curveTo((px+2*qx)/3,(py+2*qy)/3,(xx+2*qx)/3,(yy+2*qy)/3,xx,yy)
            px,py=xx,yy
        elif code==MPath.CURVE4:pen.curveTo(*coords);px,py=coords[-2:]
        elif code==MPath.CLOSEPOLY:pen.close()
    fill(col);C.drawPath(pen,fill=1,stroke=0,fillMode=1);C.restoreState()
def page(i,k,title,sub):
    box(0,0,W,H,paper)
    rule(44,31,65,col=teal,w=2)
    text(73,34,'PROJECT LANTERN     /     '+k.upper(),8.7,'BD',teal)
    text(568,34,'PRIVATE     •     28 DEC 2026',8.5,'SB',quiet,'r')
    text(44,77,title,25.0,'Ser',ink)
    para(45,103,521,sub,10.6,15,grey,'OS',2)
    rule(44,748,568)
    text(44,767,'CONSTELLATION CREW     /     CODEX DESKTOP     /     SIGN COMPARISON   1.0.0',7.7,'SB',quiet)
    text(568,767,('%02d   /   08'%i),8.2,'BD',teal,'r')
def heading(y,title):
    text(44,y,title,14,'Bold',ink)
def small(y,s):
    text(44,y,s.upper(),8.3,'BD',teal)
def cap(x,y,s):
    text(x,y,s,8.6,'SB',quiet)
def table(y,heads,xx,rows,tintrow=None,h=24):
    rule(44,y-16,568,col=grey,w=.9)
    for j,(s,x) in enumerate(zip(heads,xx)):
        text(x,y,s,8.3,'BD',grey,'r' if j else 'l')
    rule(44,y+7,568)
    for i,r in enumerate(rows):
        baseline=y+(i+1)*h
        if i==tintrow:box(44,baseline-h+7,524,h,tint)
        for j,(s,x) in enumerate(zip(r,xx)):
            text(x,baseline,s,10.4,'SB' if i==tintrow else 'OS',teal if i==tintrow else ink,'r' if j else 'l')
        rule(44,baseline+7,568)
def end():C.showPage()





panel=read('panel/results/result.json')
rank=read('rank-audit/audit.json')
assert rank["signed_ticks_including_zero"]==2905 and panel["counts"]["calls"]==256
def card(y,tag,title,line1,bg=tint,fg=teal,h=71):
    box(44,y,524,h,bg)
    text(58,y+18,tag.upper(),8.4,'BD',fg)
    text(58,y+38,title,11,'BD',ink,limit=490)
    para(58,y+55,494,line1,9.5,13,grey,'OS',maxlines=3)
def bullet(y,i,label,line1):
    dot(55,y-3,10,teal)
    text(55,y,str(i),8.7,'BD',paper,'c')
    text(76,y,label,10.7,'BD',ink)
    para(76,y+17,487,line1,10.2,14.5,grey,'OS',maxlines=3)

page(1,'Sign comparison','A second proof for seven bins',
     'A new draw resolved 182 of Astra’s abstentions. Forty-three of those were accurate deliveries. The remaining 139 were proofs that no BF16 vector can meet the exact 10% limit.')
for x,q,detail in [(44,'104','YES  /  delivered'),(224,'152','NO  /  impossible'),(404,'0','HOLD  /  unresolved')]:
    box(x,145,164,74,tint)
    text(x+13,183,q,27,'Bold',teal)
    text(x+13,205,detail,9.1,'SB',ink)
heading(254,'One seed, 256 synthetic requests')
xx=[45,316,391,470,564]
table(289,['FROZEN SOURCE','YES','NO','HOLD','WRONG'],xx,[
    ('Astra v2.9','61','13','182','0'),
    ('Astra, tiny repair','61','13','182','0'),
    ('Desktop, expanded direct','104','152','0','0'),
    ('Desktop, centered','104','152','0','0'),
    ('Desktop, integral','104','152','0','0')],3)
para(44,441,524,'The two numerical referees agreed on every one of the 16,384 words, 77 exact rounding ties, 32 nonzero equality cases and eight zero targets. The fixed Desktop comparisons all tied. No new method lost a delivery on this draw.')
small(514,'What this test can tell us')
para(44,538,524,'A separate designer wrote four synthetic families in the same Cloud session. The methods, generator and runner were locked before one seed was drawn. The designer knew earlier aggregate results. This is a prospective internal test. Its family mix does not estimate the frequency of hard requests in a model.')
card(617,'Recommendation','Keep centered as the fixed-budget comparison.','Use the integral and paired proofs for independent checks. Request an outside challenge before integration. Real V72 remains on hold.',h=86)
cap(44,727,'Source   /   panel/results/matrix.csv   •   Methods and scope   /   panel/PLAN.md')
end()

page(2,'Evidence','What recovered the answers?',
    'On panel E, the new centered reader recovered 47 deliveries without changing a single proposed word. The earlier expanded reader also recovered all 47 in a retrospective test.')
heading(157,'A targeted grid separates the explanations')
para(44,181,524,'At seven changes of integer bit length, we tested eight shapes at three adjacent odd numerators. Each row below uses the same 168 positive requests. Every one had a valid answer. Reflections produced the same outcomes and are counted separately.')
counts=[('Original signed',96),('Expanded direct',146),('One extra term',168),('Absolute moment',168),('Centered',168)]
for i,(label,n) in enumerate(counts):
    y=258+29*i
    text(45,y,label,10,'SB')
    box(185,y-11,330,12,sand)
    box(185,y-11,330*n/168,12,teal if n==168 else navy)
    text(565,y,str(n),10.3,'BD',teal if n==168 else ink,'r')
cap(185,401,'Accurate deliveries out of 168')
heading(443,'Use the size of the actual terms')
para(44,468,524,'A direct Taylor calculation bounds the uncomputed terms using the largest anticipated exponent. At the final degree m the actual products are already available. Keeping their absolute values gives a smaller rigorous bound in the same units.')
mathline(538,r'B_*=\left\lfloor 2^{-\lfloor\log_2 m\rfloor}\sum_{j=1}^{12}|f_j|\,(ja)^{m+1}\right\rfloor \ \leq\  B_{\rm old}',19,maxh=47)
para(44,585,524,'This resolved 86 previously inconclusive sign tests. Other checks already covered 64 of those cases, so the net gain was 22 deliveries. One extra direct term on six eligible bit lengths also recovered the same 22.')
card(644,'A concrete test','Tick 1,431,655,767 at degree 40','The relative error was below 10% by a gap between 2^(-4653) and 2^(-4652). The bound shrank from 1,946 to 1,890 bits. The same words passed.',h=81)
end()

page(3,'Mathematics','An exact sign by interpolation',
     'The margin can be tiny even when all 64 words are known. We can sometimes certify its sign by constructing a function that agrees at the requested point and vanishes repeatedly at zero.')
small(152,'01    Separate the proposal from its proof')
mathline(190,r'F_Z(X)=\|N(X)\|^2-100\,\|N(X)-D(X)Z\|^2,\qquad X=e^t',17)
para(44,228,524,'N is the weighted numerator in integer units. D is positive. Z is the proposed BF16 vector in the same units. A nonnegative margin proves accuracy, with equality included. A strict negative proves infeasibility only with nearestness or a separate exclusion argument.')
small(299,'02    Shift the exponents, preserving the sign')
mathline(343,r'Y(s)=e^{-6s} F_Z(e^s),\quad W(x)=\prod_{\lambda=-6}^{6}(x-\lambda)^h,\quad L=13h',17,maxh=47)
para(44,394,524,'Choose Q so that applying the differential operator W to Q gives zero. Let q(i) denote its derivative of order i at zero, starting with its value. The recurrence makes P vanish to order at least L at zero, with P(t) = Y(t).')
mathline(464,r't q_i=Y^{(i)}(0)+i q_{i-1},\quad q_{-1}=0,\quad P(s)=Y(s)+(s-t)Q(s)',16.8)
small(518,'03    Integrate through positive kernels')
para(44,542,524,'Apply W to P, transform the resulting exponentials and clear the positive scales. We obtain a sum with 13 integer coefficients. Each inverse derivative factor integrates against a positive exponential. If the coefficients all share a weak sign with one strict term, the integral has that strict sign.')
mathline(637,r'\frac{a^L}{h} W(\partial_s)P(s)=\sum_{i=0}^{12}c_i\,\sinh(s/2)^i\cosh(s/2)^{12-i}',18,maxh=46)
para(44,685,524,'Here t = a divided by a power of two in lowest terms. The integer map and its overflow guards are in contact/LIFT.md. Its refusal to vote on mixed signs motivates the next test.',9.8,14)
end()


page(4,'Integral bound','When the signs are mixed',
    'Repeated integration shrinks later terms by a predictable amount. Compare their worst possible sum with the first nonzero term. A strict inequality is enough to recover the sign.')
heading(156,'A sufficient integer test')
para(44,180,524,'Take j as the first nonzero coefficient. After restoring the row scales, bound half the argument by the smallest power of two above or equal to it. On the eligible tiny route the leading sign is safe when')
mathline(248,r'(L+j+1)|c_j|>2(j+1)\sum_{i>j}|c_i|\,2^{-r(i-j)},\quad t/2\leq 2^{-r}.',18,maxh=45)
para(44,289,524,'The ratio comes from a beta integral. We keep the first factor and bound all later factors by one. The two exponential envelopes differ by less than a factor of two. If this inequality fails or a width guard triggers, this rule supplies no new sign.')
heading(367,'How a rotation exposed a weakness')
para(44,391,524,'We built 120 requests with no acceptable vector. A coordinate decomposition worked for the plain inputs. Mixing the coordinates preserved the margin and nearest words on 59 matched pairs while hiding that decomposition.')
table(470,['METHOD','PLAIN / 61','MIXED / 59','TOTAL NO'],[45,337,451,565],[
    ('Unanimous coefficients','0','0','0'),
    ('Coordinate split','61','0','61'),
    ('Integral comparison','61','59','120'),
    ('Centered baseline','61','59','120')],2)
para(44,600,524,'On the historical 17,650 records, unanimity plus the common rules lost 12 exclusions. The integral rule recovered all 12 and matched centered. The two methods still tie on the pressure grid and the new draw.')
card(659,'Independent polynomial checks','74 correct signs and four open votes in 78 tests','These are algebraic controls. They need not correspond to legal input banks.',bg=sand,fg=amber,h=66)
end()

page(5,'Offline check','Reuse the rounding evidence',
     'A third verification method checked every proposed word on panel F. Its general sign check ran out of width on four margins. A different calculation resolved the four without changing the original record.')
heading(158,'A scaled distance to the midpoint')
para(44,182,524,'If lane i rounds to zero, the two adjacent midpoint comparisons already give nonnegative slacks. For a chosen orientation, define a slack V. Look for a lane j whose rounded magnitude is one minimum unit and whose polynomial satisfies the matching equation.')
mathline(261,r'V_i=D-2\sigma_i N_i,\qquad 99(Z_jN_j-\sigma_i N_i)=D,\qquad \sigma_i\in\{-1,1\}',16.4)
para(44,305,524,'A match only suggests a witness. The checker multiplies out both sides below and requires exact equality at all 13 coefficients. Even one strictly positive slack proves a negative margin. The nearest-word proof then excludes every BF16 answer.')
mathline(382,r'2F_Z=-99\sum_{i\ \mathrm{selected}} V_i^2',21,col=teal,maxh=47)
table(449,['F INDEX','PHYSICAL KEY PREFIX','SLACKS','FIRST TEST','PAIRED'],[45,270,359,460,565],[
    ('22','12e54a3a5eca','5','OPEN','NO'),
    ('84','ee3c85288edd','2','OPEN','NO'),
    ('85','ca805b84d616','3','OPEN','NO'),
    ('86','1be22d310bfc','1','OPEN','NO')])
para(44,579,524,'Across all 256 requests, the identity confirmed 96 exclusions and 32 exact equalities. The other 128 used different proofs. The frozen methods had already decided the four cases correctly. This is a second explanation developed after the draw.')
card(646,'Negative controls','All 512 incomplete or altered witnesses were rejected.','We removed nearestness, changed the leading coefficient, reversed an orientation or deleted the list. See contact/PAIRS.md.',h=82)
end()

page(6,'Uniform proof','Replace the weak equations',
     'Some query ticks admit a statement about every legal bank. We enlarged this sufficient set by changing the proof while keeping the centered reader and its operation schedule fixed.')
heading(154,'Signed ticks with simultaneous guarantees')
table(191,['ARGUMENT','LIST SIZE','FIRST GAP'],[45,429,564],[
    ('Original centered proof','2,509','101'),
    ('Tighter exponential bounds','2,523','101'),
    ('Replace failed equations','2,861','109'),
    ('Use nearestness and an interior anchor','2,905','113')],3)
para(44,325,524,'The last list includes every integer from −112 to 112. Each tick T means a query of T divided by 2^149. Missing ticks have no verdict from this proof. All six example calls at ±113 happened to succeed.')
heading(398,'Why the replacement preserves full rank')
para(44,423,524,'Let W have roots at each integer from zero through d, each with multiplicity p. A standard row removes one copy of one root. If s rows are too weak, retain the other rows and append the following s polynomials.')
mathline(499,r'W(u)=\prod_{j=0}^d (u-j)^p,\qquad W(u)(u-d/2)^\ell,\quad 0\leq\ell<s',18,maxh=43)
para(44,545,524,'For each scaled row f, let F be the sum of all its derivatives, starting at order zero. Then F − F′ = f. A combination of the F rows vanishing at all nodes must have at least p zeros there, counting multiplicity, plus another zero at each removed node. That exceeds the degree. The combination must vanish identically.')
card(637,'Worked example   /   tick 101','Delete rows 5 and 7. Append W and (u − 6) W.','A dependence would give 158 zeros to a polynomial of degree at most 157. The retained rows separate at their own nodes. The added rows have distinct degrees.',h=90)
end()


page(7,'Independent verification','Two bounds tighten the proof',
     'We check that the integer test separates every nonzero rounding expression and every nonzero accuracy margin from zero by more than the reader needs.')
bullet(158,1,'Move the integration anchor.',
       'Take a primitive of each row. All extrema occur at integer nodes. Weighting its derivative by a decreasing exponential cannot increase its range. Anchor at the middle of the weighted range. Half the unweighted range now bounds the error integral.')
bullet(244,2,'Prove nearestness before bounding the margin.',
       'The zero vector is available, so the nearest answer is at least as close as zero. Averaging the residual energy across bins and applying Cauchy’s inequality bounds the sum of absolute margin coefficients by 102 times 2^592.')
mathline(340,r'1\leq |H|U+E,\qquad E+\lambda U<1\quad\Longrightarrow\quad |H|>\lambda',18,col=teal)
para(44,380,524,'Here H is the nonzero exponential expression, E bounds the weighted integration error and U bounds the multiplier. Both inequalities use the same equation. Full rank supplies at least one nonzero integer. Every available row must satisfy the strict second test.')
heading(459,'Two constructions, exact rational arithmetic')
table(496,['CHECK','ROWS','MAXIMUM, ROUNDED UP'],[45,315,564],[
    ('Rounding boundary','10,164','0.181773'),
    ('Accuracy margin','18,876','0.967956')],1)
para(44,584,524,'A separate implementation multiplied every polynomial out from its linear factors. All 29,040 inequalities passed. A modular determinant check confirmed full rank of all 2,904 matrices. Three physical controls on each of the 382 newly covered signed ticks gave 764 YES and 382 NO, including 382 nonzero equalities.')
card(660,'Scope of the claim','An internally checked mathematical draft for the centered reader.','External review of the bounds, integer widths and transfer to code remains open.',bg=sand,fg=amber,h=67)
end()

page(8,'Engineering decision','Which check belongs where?',
     'Keep the optimized centered implementation as the fixed-budget baseline. Cross-check hard cases with the adaptive reference. Retain the integral argument as a distinct proof route.')
heading(156,'Measured CPU time per request')
d=read('contact/cpu13.json')
def ms(k,method,stage):
    return '%.3f'%(d['results'][k]['cpu_ns_per_call'][stage][method][1]/1e6)
rows=[]
for label,key in [('Centered, checked','centered'),('Integral, checked','integral'),('Centered, optimized','optimized'),('Adaptive oracle','adaptive')]:
    rows.append((label,)+tuple(ms(k,key,stage) for k in ('F_sample','pressure') for stage in ('query','combined')))
table(192,['CPYTHON 3.13.5  /  MS','F QUERY','F + BUILD','STRESS QUERY','STRESS + BUILD'],[45,261,342,451,565],rows,2)
para(44,327,524,'The 96-request F sample and 120 stress cases give different winners. Python 3.12 agreed on both winners. We used one shared Cloud CPU per process, ten rotated batches and the median of their mean CPU times. Building a bank uses counted rows. File I/O and setup are separate.')
heading(409,'Logical upper bounds for fixed schedules')
table(445,['READER','BYTES','PRODUCTS','ADD / SUB'],[45,318,448,565],[
    ('Absolute moment','40,921','4,350','4,454'),
    ('Centered','40,963','4,474','4,509'),
    ('Integral','46,992','4,363','4,226'),
    ('Budget','49,495','5,158','4,522')],1)
para(44,583,524,'Charge 64 word divisions separately, plus comparisons, shifts, control and movement. The ledger assumes signed 2,560-bit lanes. These figures do not measure the Python heap, memory traffic or chip performance.')
card(645,'Independent handoff','Verify both ZIPs before replay. Use the README in this supplement.','Keep the next challenge outside this development set. Report every lost delivery and every refusal. Real V72 stays on hold. Archived 407 stays quarantined. #426 stays paused.',h=85)
end()
C.save()
