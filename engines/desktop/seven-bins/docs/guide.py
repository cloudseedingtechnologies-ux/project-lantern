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
root=Path(__file__).resolve().parents[1]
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
C.setTitle('Lantern | Seven bins, one exact threshold')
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
    text(44,767,'CONSTELLATION CREW     /     CODEX DESKTOP     /     SEVEN BINS   1.0.0',7.7,'SB',quiet)
    text(568,767,('%02d   /   10'%i),8.2,'BD',teal,'r')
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



def fmt(x):return format(x,',')
def score(m,k):return tuple(fmt(m['methods'][k][key]) for key in ('YES','NO','HOLD'))
d=read('evidence/fourth/metrics.json')
e=read('evidence/fifth/metrics.json')
assert not d["failures"] and not e["failures"]
assert score(e,"centered")==("600","168","0") and score(e,"series")==("553","168","47")
assert e["methods"]["centered"]["different_words"]==0
assert read('post/independent_bounds.json')["positive_ticks"]==1254
assert read('post/comparison.json')["changed_words_or_wrong_claims"]==[]
assert read("evidence/fast.json")["count"]==17650
page(1,'Independent numerical review','Seven bins, one exact threshold',
    'A synthetic BF16 attention experiment for Cloud Seeder, Astra and Cobalt. This report covers Astra’s v2.4–v2.9 work and the separate Desktop extensions.')
box(44,143,524,194,navy)
text(61,169,'FROZEN TRIAL E     /     768 NEW REQUESTS',9,'BD','#9FE3D5')
parts=[(60,'600','accurate deliveries'),(252,'168','proven impossible'),(443,'0','unresolved')]
for x,count,kind in parts:
    text(x,226,count,41,'Bold',paper)
    text(x,248,kind,10.3,'SB','#DCF1ED')
rule(61,268,550,col='#668396')
para(61,290,484,'All 49,152 proposed words matched the independent reader. The 47 requests left open by our first signed method became accurate deliveries. None of the earlier decisions were lost.',10.6,15,paper,maxlines=3)
heading(378,'Why 47 answers could be delivered')
para(44,402,524,'For the 47 recovered requests, the proposed BF16 words were unchanged. The earlier reader could not certify their errors. By shifting the exponents around zero, we computed the sign of the error test with less cancellation. All 47 involved distinct numerical sign tests.',10.7,15.4)
mathline(484,r'100\,\Vert Y-Z\Vert_2^2\ \leq\ \Vert Y\Vert_2^2',23,col=teal)
para(44,524,524,'The limit is exactly 10%, including equality. The challenge contained 96 nonzero answers at that exact boundary, 24 zero targets and 4,429 coordinate ties. The two Python runs matched byte for byte.',10.5,15)
heading(599,'What this supports')
para(44,622,524,'Use the centered reader as a candidate for independent verification. A draft proof covers every legal bank on 2,509 specified query ticks. The full query domain is much larger. The test was designed and run in one Cloud environment.',10.6,15)
rule(44,682,568)
text(44,704,'REAL V72    /    HOLD',9,'BD',amber)
text(568,704,'SYNTHETIC DATA    •    CPU ONLY',9,'BD',quiet,'r')
cap(44,729,'Private evidence   /   Lantern Desktop Seven Bins v1.0.0    •    Internal review, proof drafts')
end()


page(2,'What we reproduced','Six releases, six different questions',
    'All six original archives and checksum files survived replay unchanged. We verified 652 internal hashes. The releases use different test sets, so their pass rates do not form a learning curve.')
small(158,'Astra’s sequence   /   selected results and limits')
def timeline(y,version,tag,body,last=False):
    if not last:rule(52,y,52,y+68,line,1.1)
    dot(52,y-4,3.6,teal)
    text(69,y,version,11,'BD',teal)
    text(114,y,tag,11,'BD')
    para(114,y+17,452,body,9.7,13.6,grey,maxlines=3)
timeline(186,'2.4','Prefix summaries and full-vector repairs',
    '64,513 lengths on one synthetic stream. The three relevant replay paths passed. The unrelated crew path was skipped. A separate join recovered all 50 repair vectors.')
timeline(254,'2.5','Multiple anchors protect selected cancellations',
    '476,175 prefix–anchor checks. The two-anchor test certified 343 of 603 cancellation cases. The other 260 had no feasible BF16 answer. Early prefixes use extra storage.')
timeline(322,'2.6','Adaptive selection traded some answers for others',
    'The indexed 12-anchor development comparison gained 427 and lost 344. The later combined method reached 4,106 feasible development cases. All 17 ledgers replayed.')
timeline(390,'2.7','Sign factors separate identity from small magnitude',
    'An adaptive decision rule classified 8,806 requests, including 6,313 feasible ones. Removing verified square factors saves work. Precision can still grow.')
timeline(458,'2.8','Bounded computation left a meaningful gap',
    '6,940 certified answers on 10,034 requests. Our later independent grading excludes the remaining 3,094 for this panel. An old abstention alone proves nothing.')
timeline(526,'2.9','Shifting the origin rescued difficult signs',
    'We independently reproduced 1,524 feasible and 876 infeasible cases. Of those, 480 hit exactly 10%. Later midpoint tests exposed eight abstentions.',True)
box(44,598,524,117,tint)
text(59,621,'The connection to our earlier rounding work',13,'Bold',teal)
para(59,643,493,'Against Astra’s full 64-word repairs, the Desktop pair-sum answer had smaller error in 47 of 50 rows. Astra won three. The nearest-BF16 supplement improved all 50. Its worst relative error was 0.1960%, versus 1.5787% for Astra’s repair. These figures compare output quality. They do not establish equal cost.',10.2,14.8,ink,maxlines=5)
cap(44,734,'Sources   /   input/metadata.json    •    evidence/history    •    engineering/comparison.json')
end()

page(3,'The decision','One proposal, two separate proofs',
    'The seven bins hold weighted sums. At query time the reader rounds 64 coordinates and then checks the entire vector. Either step can be difficult on its own.')
small(151,'01    /    Bank construction')
para(44,173,524,'Each token has a slope j from 0 to 6, an integer mass exponent from −144 to 0 and 64 finite BF16 values of magnitude at most one. Up to 65,536 tokens are allowed. Express values in units of the least positive BF16 number. Reverse the bins for a negative tick.',10.4,15)
mathline(243,r'X=e^{|T|/2^{149}},\qquad D(X)=\sum_{j=0}^{6} d_jX^j,\qquad Y=\frac{\sum_{j=0}^{6} N_jX^j}{D(X)}',17,maxh=47)
para(44,283,524,'Each bin stores an integer mass and 64 signed integer numerators. All masses are nonnegative and their sum is positive. The common scale cancels.',10.4,15)
rule(44,316,568)
small(341,'02    /    Rounding')
mathline(371,r'H(X)=2N_r(X)-(z_{\mathrm{lo}}+z_{\mathrm{hi}})D(X)',17)
para(44,401,524,'The sign of H selects a side of the adjacent midpoint. A strict error bound certifies the word. Exact coefficient identities identify ties at nonzero ticks, and ties go to the even word. Tick zero uses exact arithmetic. A claimed nearest vector must pass every coordinate check.',10.4,15)
rule(44,457,568)
small(481,'03    /    Relative error')
box(44,498,524,65,tint)
mathline(530,r'F_Z(X)=\Vert N(X)\Vert_2^2-100\,\Vert N(X)-D(X)Z\Vert_2^2',19,col=teal)
para(44,586,524,'The degree is at most twelve. A nonnegative value proves the actual returned vector meets the inclusive 10% limit. A negative value rules out this vector. To exclude every BF16 answer, also prove nearestness or use a separate distance bound.',10.4,15)
heading(659,'Why a zero answer needs special care')
para(44,682,524,'A true zero needs exactly zero. A tiny nonzero target can round entirely to zero and still have 100% relative error. Treating these cases alike would turn an impossibility into a false success.',10.3,15)
cap(44,734,'Proofs   /   review/wide    •    review/series    •    independent/referee.py')
end()

page(4,'The repair','Shift the exponents, keep the sign',
    'When a query is tiny, the decisive quantity can be thousands of bits below the dominant terms. The centered reader computes its sign before that information disappears.')
small(150,'The observation')
mathline(184,r'W(t)=e^{-6t}F(e^t)=f_6+\sum_{j=1}^{6}\left(f_{6+j}e^{jt}+f_{6-j}e^{-jt}\right)',17.8)
para(44,223,524,'The factor is strictly positive. Pairing opposite exponents reduces twelve nonzero strides to six. The same squared stride advances alternating even and odd terms. No second answer is proposed.',10.5,15)
small(290,'The update   /   exact integers before clipping')
mathline(323,r's_r=r\,2^k s_{r-1}+\sum_{j=1}^{6}\left(f_{6+j}+(-1)^r f_{6-j}\right)(ja)^r',18)
mathline(362,r'0<t=|T|/2^{149}=a/2^k\leq 2^{-64},\qquad a\ \mathrm{odd},\qquad 6a<2^{41}',16.2,col=teal)
para(44,389,524,'Use the centered update only in this range. The bit length of 6a determines the series order in advance. Other queries follow the original wide route.',10.4,15)
box(44,418,524,102,tint)
mathline(451,r'\ell=\mathrm{bitlength}(6a),\qquad m=\min\{168,\,2\lfloor820/\ell\rfloor\}',16.6,col=teal)
mathline(493,r'J=\frac{\sum_j|f_j|}{m!}\,2^{(m+1)(\ell-k)-\lfloor\log_2m\rfloor}',17,col=teal)
para(44,547,524,'J bounds the omitted terms in centered units. A strict vote requires the Taylor sum to clear that radius. The state is clipped only when later terms cannot overturn the sign. The online integer lanes stay within 2,560 bits under the proposed schedule.',10.5,15)
heading(620,'A counterexample to the first repair')
para(44,643,524,'At k = 132, two 35,357-token constructions with odd numerators 65,535 and 65,537 both require NO. The earlier rule proved only the first. On the full 16-case legal grid it abstained eight times. Centering recovered those eight exclusions in retrospective testing.',10.4,15)
cap(44,734,'Evidence   /   post/controls.json    •    post/comparison.json    •    review/centered')
end()


page(5,'Trials and controls','What the frozen readers decided',
    'Each row below uses the reader frozen for that draw. An answer is a verified delivery. A NO proves that the BF16 output grid contains no accurate vector. A HOLD leaves the case open.')
table(165,('TRIAL AND READER','REQUESTS','YES','NO','HOLD','WRONG'),(49,275,347,411,490,560),
    [('v2.9 original panel','2,400','1,524','876','0','0'),
     ('A   /   Direct','1,408','915','308','185','0'),
     ('B   /   Polar','1,440','753','387','300','0'),
     ('C   /   Wide','768','392','376','0','0'),
     ('D   /   Signed','768','400','368','0','0'),
     ('E   /   Centered',fmt(e['total']),*score(e,'centered'),'0')],5,h=24)
para(44,343,524,'The data change from row to row. A and B exposed missing decisions and informed later readers. We kept their original misses in the ledgers. These are separate experiments, with one random draw per new design.',10.2,15)
heading(411,'Hold the inputs fixed to see what changed')
def graph(y,m,methods):
    x,w=167,279
    for j,(name,k) in enumerate(methods):
        yy=y+23*j
        a=m['methods'][k]
        text(45,yy+9,name,9.5,'SB')
        base=x
        for v,col in zip(('YES','NO','HOLD'),(teal,navy,'#DEA861')):
            size=w*a[v]/m['total']
            if size:box(base,yy,size,11,col)
            base+=size
        text(565,yy+9,' / '.join(score(m,k)),9.3,'SB',ink,'r')
for x,col,label in [(44,teal,'YES'),(101,navy,'NO'),(155,'#DEA861','HOLD')]:
    box(x,429,9,9,col)
    text(x+14,437,label,8,'BD',quiet)
text(565,437,'YES  /  NO  /  HOLD',8.2,'BD',quiet,'r')
graph(454,d,[('D    Astra v2.9','astra'),('D    Wide','wide'),('D    Signed','series')])
rule(44,524,568)
graph(539,e,[('E    Astra v2.9','astra'),('E    Signed','series'),('E    Centered','centered')])
box(44,623,524,87,sand)
text(58,645,'A request count can exaggerate mathematical diversity',11.6,'Bold',amber)
para(58,666,492,'The 92 recovered D requests have different physical inputs. Once we remove overall scale and sign, they reduce to 31 distinct tick and polynomial pairs. This grouping describes the sign tests. A system still has to verify every original request.',10,14,ink)
cap(44,733,'Evidence   /   PLAN through PLAN5    •    evidence/*/metrics.json    •    evidence/variety.json')
end()

page(6,'Worked example','Inside the limit by a tiny fraction',
    'Among the 47 recovered answers, this is the one closest to 10%. A separate 64-coordinate check starts with the physical rows and uses no code from the centered reader.')
r=read('example/woven40-96.json')
assert r['tick']==-130739 and len(r['rows'])==468 and sum(u[3] for u in r['rows'])==53649
box(44,143,524,68,navy)
for x,v,label in [(60,'-130,739','signed tick'),(226,'53,649','tokens'),(410,'468','counted rows')]:
    text(x,177,v,23,'Bold',paper)
    text(x,196,label,10,'SB','#CDE7E6')
small(244,'01    /    Bound every physical weight')
para(44,268,524,'Leave the negative tick in place. Each of the seven exponents lies between −1 and 0, so successive odd and even Taylor sums enclose the exact exponential. Both endpoints use one integer denominator.',10.5,15)
mathline(326,r'x_j=jT/2^{149},\qquad \sum_{r=0}^{49} x_j^r/r!\ \leq\ e^{x_j}\ \leq\ \sum_{r=0}^{48} x_j^r/r!',17.6)
small(375,'02    /    Check the rounded vector')
para(44,399,524,'Multiply the bounds by the row masses. Reverse their order for negative values. Here each proposed coordinate is zero or at most two subnormal units in magnitude. Every error interval lies strictly within half a unit, so all 64 words are uniquely nearest.',10.5,15)
small(465,'03    /    Test the actual error')
para(44,489,524,'Sum the squared error intervals and the squared target intervals separately. Cross-multiplying two rational cutoffs proves the following bracket for the gap in relative error.',10.5,15)
box(44,530,524,74,tint)
mathline(567,r'2^{-5187}<\frac{1}{10}-\frac{\Vert Y-Z\Vert_2}{\Vert Y\Vert_2}<2^{-5186}',22,col=teal)
heading(642,'Try this one first')
text(44,666,'python3 -IBS example/verify.py',11.8,'BD',teal)
para(44,690,524,'The standalone script checks the data digest, physical identity, nearest words and both inequalities. It needs only the adjacent JSON and the Python standard library.',10.4,15)
cap(44,734,'Trial E   /   woven40, serial 96     •     example/woven40-96.json     •     evidence/spotlight.json')
end()

page(7,'Proof scope','Where the decision is guaranteed',
    'The proof drafts address two questions. How close to 10% can any query get before we might abstain? For which ticks can we rule out an abstention altogether?')
small(154,'All ticks    /    Sufficient margins')
mathline(192,r'\eta\leq\frac{1}{10}-2^{-4461}\ \Longrightarrow\ \mathrm{YES}\qquad\quad\eta\geq\frac{1}{10}+2^{-4461}\ \Longrightarrow\ \mathrm{NO}',17.4)
para(44,231,524,'Here η is the best possible BF16 relative error on a nonzero target. The wide reader uses 4,800 fractional bits represented by several bounded pieces. Decisions inside the small gap can still be correct. A stored zero handles an exact zero target.',10.4,15)
rule(44,289,568)
small(314,'Listed ticks    /    Every permitted bank')
text(44,362,'2,509',35,'Bold',teal)
para(175,340,387,'Signed ticks including zero, with 1,254 positive magnitudes and all integers from −100 through 100. These ticks are a tiny subset of the full domain.',10.4,15)
mathline(404,r'\max_i (E_i+\lambda U_i)<1\quad\Longrightarrow\quad\left|\sum_{j=0}^d h_j e^{jt}\right|>\lambda',18)
para(44,447,524,'A full-rank integer matrix produces a nonzero integer for every nonidentity coefficient vector under consideration. Integrating the auxiliary polynomials bounds its error. We verified the strict inequalities for rounding and final sign with two separate calculations.',10.3,15)
table(524,('NONIDENTITY TEST','DEGREE','MULTIPLICITY','MAXIMUM LHS*'),(50,279,419,560),
      [('Adjacent midpoint','6','4','0.660105'),('Final accuracy margin','12','12 or 13','0.934317')],1,h=25)
cap(44,602,'* Rounded upward. Identities use exact comparisons. Each listed tick passed both tests.')
heading(641,'Why the remaining uncertainty matters')
para(44,664,524,'The argument covers all banks only on the listed ticks. We also ran three control banks at each tick. Those 7,527 checks probe the implementation. The mathematical proof still needs outside review.',10.4,15)
cap(44,733,'Derivation   /   review/short_proof    •    review/centered    •    post/README.md and region.json')
end()


page(8,'Integration test','Spend precision near a midpoint',
    'After the frozen experiments, we tried a separate way to save work. A bound on one coordinate can show that a lower precision answer is comfortably inside the error limit.')
small(148,'First attempt    /    Accurate answers, different words')
para(44,171,524,'The gate chose 1,052 of 16,882 earlier requests. Its first 192-bit implementation passed the error test on all 1,052, yet 273 vectors differed from the nearest BF16 answer. Across them, 6,190 coordinates changed. This attempt remains in the evidence.',10.4,15)
small(239,'Correction    /    Verify the ambiguous side')
para(44,263,524,'Use the low calculation to locate the rounding boundary. If a coordinate lies close enough to matter, compare it with that midpoint using the centered reader’s full precision. Form one final vector and verify the margin on those exact words.',10.4,15)
box(44,321,524,66,tint)
text(60,364,'6,190 / 6,190',22,'Bold',teal)
para(240,346,310,'changed words restored. All 1,052 selected requests matched the true nearest vector in this replay.',10,14,ink,'OS',3)
heading(427,'The gain depends on the input')
times=read('evidence/recorded/gate-python3.13.json')
assert times["python"]=="3.13.5"
def ms(label,tag,stage):
    v=times['results'][tag][stage]['median_cpu_wall_ns']
    return (label,)+tuple(format(v[k][0]/1e6,'.2f') for k in ('v29','fast','filtered','adaptive'))
table(464,('160 REQUESTS EACH','V2.9','CENTERED*','FILTERED','ADAPTIVE'),(50,270,376,461,561),[
    ms('Difficult, query only','historical','query'),
    ms('Dense, query only','density','query'),
    ms('Difficult, build + query','historical','combined'),
    ms('Dense, build + query','density','combined')],1,h=23)
cap(44,585,'* Optimized centered reader. Milliseconds of process CPU per request on CPython 3.13.5.')
para(44,611,524,'The dense control changes the targets by replacing zero coordinates. All four readers delivered 160 answers. In the difficult sample, v2.9 left 75 unresolved. The other readers returned 89 answers and 71 exclusions. Every call counted.',10.2,14.5)
para(44,676,524,'These are medians of rotated batch means on one shared Cloud CPU. Inputs were pre-parsed. The filtered schedule has data-dependent work. No model or hardware speed claim follows.',10.1,14.5)
cap(44,734,'Evidence   /   review/lazy    •    branch/filtered.json    •    evidence/recorded/gate-python3.13.json')
end()

page(9,'Resource accounting','What fits in the arithmetic budget',
    'Each verifier proposes one BF16 vector. The table follows Astra’s arithmetic convention. Comparable logical counts still allow very different execution costs.')
table(171,('QUERY METHOD','PRODUCTS','ADDS*','LOGICAL BYTES'),(50,303,425,560),[
    ('Astra v2.9','3,799','3,832','41,305'),
    ('Desktop wide','4,018','4,226','40,274'),
    ('Desktop centered','4,474','4,509','40,963'),
    ('Optional filter and fallback','4,480','4,517','41,021'),
    ('Ceiling','5,158','4,522','49,495')],2,h=24)
para(44,325,524,'* Adds include subtractions. Every method gets one query on a built bank with verified tables. Charge validation, building, image creation and external review separately.',10.4,15)
heading(391,'How 4,800 fractional bits can fit')
para(44,416,524,'Split a number into four 1,200-bit base digits with room in the top digit. Multiply the digit pairs and propagate carries from low to high before taking the floor. Later contractions use a different split. The proposed schedule keeps each signed arithmetic lane within 2,560 bits.',10.5,15)
box(44,473,524,84,sand)
text(59,499,'Only five additions left in the optional path',12,'Bold',amber)
para(59,521,487,'A device that implements comparisons by subtraction needs its own count. Include the 64 rounding divisions with remainders and up to 336 clamp comparisons.',10.2,15,ink)
heading(601,'What the CPU equivalence test checked')
para(44,626,524,'Across 17,650 mixed requests the faster centered implementation reproduced the complete records, including vote, endpoints, proof fields and 1,129,600 proposed words. The total includes development, stress and replay cases. It is a regression test.',10.5,15)
cap(44,734,'Evidence   /   review/wide/COST.md    •    review/centered    •    review/lazy    •    evidence/fast.json')
end()

page(10,'Memory and next steps','A fixed bank still has a cost',
    'A fixed number of counters can hide growing integer widths. We checked Astra’s cancellation argument and sharpened it for the capped, seven-bin setting.')
heading(160,'Why 16 KiB can fail')
para(44,185,524,'If two distinct prefixes lead to the same state, a shared suffix can cancel one and leave the other with a different answer. In the seven-bin construction, a late query can force opposite feasibility labels. Even a one-bit verdict must remember enough about the prefix.',10.5,15)
table(271,('QUANTITY','BYTES','WHAT IT COVERS'),(50,332,559),[
    ('State lower bound*','16,385','Streaming coverage promise'),
    ('Constructed offline frame','16,445','Full algebraic envelope'),
    ('Byte-aligned bank','16,727','Seven integer bins'),
    ('Centered working budget','40,963','Bank, image and scratch'),
    ('Optional filtered budget','41,021','Includes 58 extra bytes')],0,h=24)
para(44,426,524,'* Proof draft. Deterministic one-pass input, arbitrary order, no rereading, no free side channel and a query supplied later. The machine must deliver on the promised feasible subset and must never give a false YES. An always-abstaining machine escapes the argument.',10.1,14.5)
mathline(498,r'Y\ne0,\qquad\eta\leq\frac{1}{10}-2^{-1059}\qquad\Longrightarrow\qquad\mathrm{delivery\ required}',15.6)
para(44,538,524,'The offline frame is optimal in whole bytes for a larger set of integer states. This does not prove that any streaming verifier needs exactly 16,445 bytes. All working-memory figures are logical layouts. A physical implementation remains unmeasured.',10.1,14.5)
rule(44,587,568)
heading(617,'Two checks for the crew')
para(44,642,524,'Astra can begin with the 53,649-token example, then challenge the all-bank proof. Cobalt can audit arithmetic, carries, live storage and the 64 simultaneous midpoint cases. Keep any integration work in a separate copy.',10.3,14.5)
text(44,709,'General flat inference remains open. Real V72 remains on HOLD.',10.5,'BD',amber)
cap(44,734,'Start   /   python3 -IBS example/verify.py     •     See HANDOFF.md for the full replay.')
end()
C.save()
