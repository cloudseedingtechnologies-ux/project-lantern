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
totals=read('fresh_scores.json')['totals']
summary=read('comparison.json')['matched']
case=next(r for r in read('prefix_bounds.json')['rows'] if r['line']==1644)
times=read('timing.json')['summary']
assert totals['closer']==100 and totals['same']==188 and totals['farther']==0
assert case['bf16_floor'][1]<case['best_completion'][0]<case['desktop'][0]
assert summary['extra256']['nearest']==summary['extra256']['strict_vs_BF16']==50
fonts='/usr/share/fonts/truetype/'
for key,f in [('OS','open-sans/OpenSans-Regular'),('SB','open-sans/OpenSans-Semibold'),
      ('BD','open-sans/OpenSans-Bold'),('Ser','noto/NotoSerif-Regular'),('Bold','noto/NotoSerif-Bold')]:
    pdfmetrics.registerFont(TTFont(key,fonts+f+'.ttf'))
mpl.rcParams['mathtext.fontset']='stix'
W,H=612,792
C=canvas.Canvas(str(target),pagesize=(W,H),invariant=True,pageCompression=1)
C.setTitle('Lantern | How to certify the nearest BF16 answer')
C.setAuthor('Constellation Crew / Codex Desktop')
C.setCreator('Codex Desktop / Project Lantern')
C.setSubject('Integer certificates for synthetic attention, missing values and cost')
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
    text(44,767,'CONSTELLATION CREW     /     CODEX DESKTOP     /     NEAREST BF16   1.1.0',7.7,'SB',quiet)
    text(568,767,('%02d   /   04'%i),8.2,'BD',teal,'r')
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

page(1,'Numerical result','All 3,200 words, certified',
   'We kept all 1,678 accurate originals from Astra’s 1,728 synthetic cases. For each of the 50 strict misses, we proved the closest possible 64-coordinate BF16 replacement in Euclidean distance.')
small(155,'01     /     The comparison with Cobalt’s saved words')
para(44,180,524,'Cobalt’s v2.4 record preserves the first eight words of each replacement. Give it the best possible other 56 BF16 words, chosen with full knowledge of the target. The new result still has strictly smaller error on every one of the 50 cases.',10.5,15.4,maxlines=3)
box(44,233,524,157,tint)
text(57,254,'Receipt 1644   /   The one comparison that the first version left open',10.4,'BD',teal)
text(57,272,'Relative error (%)   •   Detail from 0.120% to 0.125%   •   Smaller is better',8.6,'SB',grey)
def pt(p):return 211+(p-.120)/.005*260
for j in range(6):
    x=pt(.120+.001*j)
    rule(x,286,x,367,col='#C0D7D1')
    text(x,381,'%.3f'%(.120+.001*j),8.2,'SB',grey,'c')
for j,(name,field,c) in enumerate([('Desktop 1.0','desktop',navy),('Best eligible completion','best_completion',amber),('Desktop 1.1','bf16_floor',teal)]):
    y=301+j*27;e=case[field][1]/1e13
    text(57,y,name,9.6,'SB',c)
    rule(pt(.120),y-3,pt(e),col=c,w=1.5);dot(pt(e),y-3,3.6,c)
    text(554,y,'%.7f%%'%e,10,'BD',c,'r')
para(44,414,524,'The actual historical tail remains unknown. If arbitrary real numbers were allowed for the other words, 48 of the 50 comparisons would still be strict. Lines 1644 and 1674 depend on the BF16 constraint.',9.8,14.5,maxlines=3)
heading(479,'What the extra proof costs')
def row(name,k):
    p=summary[k]
    return [name,str(p['strict_vs_BF16'])+'/50',str(p['nearest']),str(p['peak']),format(p['total_attempted'],','),'%.5f%%'%(math.ceil(p['max_ppq']/1e8)/1e5)]
table(516,['Policy after the initial check','Wins','Nearest','Peak','Attempts','Worst error ≤'],
      [48,264,326,381,468,563],
      [row('Desktop 1.0','base'),row('Multiple mass groups¹','extra_multiple'),
       row('Up to 128 pairs','extra128'),row('Up to 256 pairs','extra256')],3,24)
para(44,645,524,'¹ Limit the extra proof to at most 128 pairs and multiple mass groups. It changes three vectors for 192 additional terms. This is the smallest successful upgrade tested on the original set.',9.5,13.7,maxlines=3)
para(44,690,524,'Wins compare against every finite BF16 completion. Peak counts terms in one final proof. Attempts count all terms tried across the 50, including the earlier method. Policies here are retrospective. The fixed follow-up is on page 3.',9.3,13.4,maxlines=3)
end()

page(2,'Proof in one page','Bound the difference within each pair',
     'The stored pair sum accounts for what the two rows have in common. Only the difference of their mass-weighted residuals needs an error allowance. The identities below hold for unequal masses.')
small(152,'01     /     Shift the fit to the part the table does not already know')
mathline(189,r'y=\frac{\sum_i m_i e^{s_i} V_i}{16\sum_i m_i e^{s_i}},\qquad |s_i|\leq 3,\quad \|V_i\|_\infty\leq 16,\quad n=\sum_i m_i',16.3)
mathline(239,r'P_i=\left\lfloor 2^{85}\sum_{a=0}^{30}\frac{s_i^a}{a!}\right\rfloor,\quad D=\sum_i m_i P_i,\quad r=P-(q+2^{35}F\theta)=P-f',15.6)
para(44,278,524,'The original proxy q and moments F are fixed. A pivoted QR factorization proposes integers. The checker recomputes the fit exactly. Each row belongs to one verified pair. Its sum is zero or a signed unit vector.',9.7,14.5,maxlines=3)
mathline(335,r'\delta_k=V_i+V_j,\quad c_k=m_i r_i-m_j r_j,\quad H=\sum_i m_i f_i V_i+\sum_{k=(i,j)} m_j r_j\delta_k',15.6)
box(44,368,524,84,tint)
mathline(394,r'\sum_i m_iP_iV_i=H+\sum_{k=(i,j)}c_kV_i,\qquad B=16\left(\sum_k |c_k|+nE\right)',16.5,col=teal)
mathline(431,r'E=1+\left\lceil\frac{32\cdot 2^{85}\cdot 3^{31}}{29\cdot 31!}\right\rceil=3{,}206{,}557,\qquad D>nE',14,col=teal,maxh=29)
small(481,'02     /     Certify the words that will actually be returned')
para(44,505,524,'The Taylor tail has ratio at most 3/32 after degree 30. E pays for the tail and floor. B pays for the residuals and the full exponential error. For each coordinate, take both endpoint choices for the positive denominator.',9.9,14.3,maxlines=3)
mathline(565,r'y_\ell\in I_\ell=\frac{[H_\ell-B,\ H_\ell+B]}{16[D-nE,\ D+nE]},\qquad \mathrm{RN}_{\mathrm{BF16}}(\inf I_\ell)=\mathrm{RN}_{\mathrm{BF16}}(\sup I_\ell)',15.6)
para(44,606,524,'When the two rounded words agree, monotonicity gives the nearest BF16 value for that coordinate. Squared Euclidean loss adds over coordinates. A second checker proves strict separation from each neighboring midpoint by integer products.',10,14.6,maxlines=3)
rule(44,654,568)
para(44,677,524,'Keep an original if its relative error is at most 10%. Change it only after proving a strict miss, all 64 rounding cells and a replacement error at most 0.5%. For a zero target only zero passes. Inconclusive evidence yields HOLD.',10,14.6,teal,'SB',3)
end()

page(3,'Independent checks and cost','A second test on 288 fresh cases',
     'We froze the new rule and inputs before scoring. Each of the 24 synthetic streams had 12 queries at gain 16. Reordering every stream gave 576 calls and 288 distinct comparisons.')
small(154,'01     /     Each case counts once')
table(188,['Row masses','Cases','Kept','Corrected','Closer','Lost'],[48,277,344,428,503,563],
    [['All one','72','47','25','25','0'],['First two weigh 128','72','62','10','10','0'],
     ['One mass changed','72','53','19','19','0'],['Twelve masses changed','72','26','46','46','0'],
     ['All four groups','288','188','100','100','0']],4,21.5)
para(44,329,524,'All 100 corrections were closer than the wider 1.0 rule. The worst corrected error fell from 0.33028% to 0.22459% (rounded). Both versions answered every query. Every pair of row orders gave the same proof coefficients, decision and 64 delivered words.',10,14.5,maxlines=3)
heading(398,'What it costs to work from the moment table')
def speed(k):
    return [k+' rows' if k!='0' else 'All streams']+['%.3f'%(times[k][m]['median_ns']*1e-9) for m in ('raw','wide','pair')]
table(435,['CPU seconds','Direct raw values','Wider 1.0','Nearest 1.1'],[48,320,440,563],
    [speed(k) for k in ('128','256','512','0')],3,21.8)
para(44,552,524,'Each cell is the median of three rotations. One order per input, one CPU thread, eight streams per size. Includes state preparation, QR when used and answer checks. Excludes imports, fixture generation and independent scoring. Total medians need not add across sizes.',9.5,13.8,maxlines=3)
box(44,606,524,117,sand)
text(57,629,'The direct scan has a different access requirement',11.6,'BD',amber)
para(57,651,496,'The nearest method tried 43,008 terms against 7,255 for the wider rule. Direct evaluation read all the raw values. Its timed check enforced the error limit and its words matched afterwards. Page 4 also charges the scan for proving the rounding.',9.6,13.7,grey,'OS',3)
text(57,709,'Cloud CPU only. No hardware, model or throughput qualification. Real V72 remains on HOLD.',9.4,'SB',amber)
end()

page(4,'Full-information option','When the same rows serve many queries',
    'A full scan can use different weights for the two rows of each pair. We tested this option with a strict rounding check on every correction and charged the cost of preparing each stream.')
small(153,'01     /     One representative and one sum symbol per pair')
mathline(187,r'm_i w_i V_i+m_j w_j V_j=(m_i w_i-m_j w_j)V_i+m_j w_j\delta_k,\qquad \delta_k=V_i+V_j',15.3)
para(44,221,524,'On the 288 cases from page 3, reversible paired packets used 40.31% fewer bytes than ordinary base-33 packets. At 512 rows they used 14,376 bytes versus 24,104 including each digest. Every row and its position were recovered exactly.',9.8,14.2,maxlines=3)
small(287,'02     /     New query draws on the same 24 streams    •    All six gains')
text(44,311,'Median CPU seconds, including preparation',10.6,'SB',ink)
text(568,311,'Lower is better',9.2,'SB',grey,'r')
t=read('reuse_timing.json')['summary']
coordinates=lambda i,s:(72+65*i,500-55*s)
for sec in range(4):
    y=coordinates(0,sec)[1]
    rule(71,y,406,col=line)
    text(60,y+3,str(sec),8.5,'SB',quiet,'r')
for j in range(6):
    x=coordinates(j,0)[0]
    text(x,517,str(12*(j+1)),8.2,'SB',quiet,'c')
text(234,535,'Queries per stream',9.1,'SB',grey,'c')
for method,name,c,shift in [('ordinary','Ordinary packet',quiet,-8),('direct','Direct in memory',navy,-1),
                           ('weighted','Paired packet',amber,0),('resident','Paired in memory',teal,12)]:
    v=[x/2e9 for x in t[method]['twice_median']]
    pts=[coordinates(j,x) for j,x in enumerate(v)]
    for a,b in zip(pts[:-1],pts[1:]):rule(*a,*b,col=c,w=1.45)
    for a,b in pts:dot(a,b,2.9,c)
    x,y=pts[-1]
    rule(x+3,y,417,y+shift,col=c,w=.8)
    text(422,y+shift+3,name,9.0,'SB',c)
    text(566,y+shift+3,'%.3f'%v[-1],9.3,'BD',c,'r')
para(44,561,524,'Four rotations, each with cold scalar tables. Pairing in memory took 20.5% less total CPU time at 72 queries. The paired packet lost to direct memory at 12 and won at 24 in all four runs. The samples share the same inputs. Treat the crossover as specific to this experiment.',9.8,14.3,maxlines=3)
box(44,614,524,112,tint)
text(57,637,'Which path to use',11.8,'BD',teal)
para(57,659,496,'Use in-memory pairing for resident, compatible rows. Use the reversible packet for transport. Both retain full information. Use the certificate on page 2 when queries are limited to the existing moment table.',9.7,13.6,grey,'OS',3)
text(57,711,'1,728 new calls   /   1,698 distinct inputs   /   1,623 preserved   /   105 nearest corrections',9.7,'BD',teal)
end()
C.save()
