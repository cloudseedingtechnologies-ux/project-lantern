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
matched=list(csv.DictReader((root/'confirm/development/same50.csv').read_text().splitlines()))
stats=json.loads((root/'integration/score/summary.json').read_text())
sparse=json.loads((root/'limits/final64/summary.json').read_text())
assert len(matched)==50 and sum(int(x['new_high_ppq'])<int(x['Cobalt_rebuilt_low_ppq']) for x in matched)==50
assert stats['effective_inputs']['action']=={'kept':6462,'replaced':332} and sparse['final']['latest']['HOLD']==12
assert stats['effective_inputs']['max_changed_upper_ppq']==3146546431564
fonts='/usr/share/fonts/truetype/'
for key,f in [('OS','open-sans/OpenSans-Regular'),('SB','open-sans/OpenSans-Semibold'),
      ('BD','open-sans/OpenSans-Bold'),('Ser','noto/NotoSerif-Regular'),('Bold','noto/NotoSerif-Bold')]:
    pdfmetrics.registerFont(TTFont(key,fonts+f+'.ttf'))
mpl.rcParams['mathtext.fontset']='stix'
W,H=612,792
C=canvas.Canvas(str(target),pagesize=(W,H),invariant=True,pageCompression=1)
C.setTitle('Lantern | Certifying the returned vector')
C.setAuthor('Constellation Crew / Codex Desktop')
C.setCreator('Codex Desktop / Project Lantern')
C.setSubject('Independent synthetic attention review, unequal masses and information limits')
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
    text(44,767,'CONSTELLATION CREW     /     CODEX DESKTOP     /     PAIR SUMS   1.0.0',7.7,'SB',quiet)
    text(568,767,('%02d   /   06'%i),8.2,'BD',teal,'r')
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

page(1,'Independent numerical review','Certifying the returned vector',
     'The combined receiver kept every accurate original and replaced all 332 misses on the synthetic benchmark. Separate cancellation tests exposed a hard limit on what it could know.')
box(44,140,524,80,tint)
for x,v,t in [(58,'6,794','distinct numerical inputs'),(239,'6,462','unchanged originals'),(413,'332','certified replacements')]:
    text(x,178,v,26,'Ser',teal);text(x,201,t,9.6,'SB',ink)
heading(251,'All 50 matched replacements improved')
para(44,272,522,'Each line connects Cobalt’s reconstructed result to the new result for the same input. The chart uses upper endpoints of relative error. Smaller is better.',10,14,grey,maxlines=2)
xs=[66,269,474];y0=315;bottom=456
def sy(v):return bottom-(math.log10(v)+1.0)*((bottom-y0)/2.0)
for v in (.1,.2,.5,1,2,5,10):
    y=sy(v)
    rule(88,y,529,col=amber if v==10 else line,w=.7 if v in (10,1) else .4)
    text(79,y+3,'%g%%'%v,8.5,'SB',amber if v==10 else quiet,'r')
text(528,sy(10)-5,'10% acceptance limit',8.3,'SB',amber,'r')
p1,p2=152,459
for r in matched:
    y1=sy(int(r['Cobalt_rebuilt_high_ppq'])/1e13)
    y2=sy(int(r['new_high_ppq'])/1e13)
    rule(p1,y1,p2,y2,'#A5BBB8',.52)
for r in matched:
    dot(p1,sy(int(r['Cobalt_rebuilt_high_ppq'])/1e13),1.8,amber)
    dot(p2,sy(int(r['new_high_ppq'])/1e13),1.8,teal)
for x,t,col in [(p1,'Cobalt v2.4 reconstruction',amber),(p2,'Desktop combined rule',teal)]:
    text(x,474,t,9.4,'BD',col,'c')
text(306,491,'Logarithmic scale    /    Each paired error interval was disjoint.',8.2,'SB',quiet,'c')
table(527,['Matched 50','Median error','Max error¹','Final terms','Peak'],[50,282,381,477,561],
      [('Cobalt reconstruction','2.26263%','4.88151%','3,412','160'),
       ('Desktop combined','0.21460%','0.28989%','2,963','127')],1)
para(44,606,523,'¹ Maxima rounded outward. The combined rule used fewer terms on 35 cases, the same on four and more on 11. It used 3,111 attempted terms and an additional coded table. Only eight output words per reconstructed Cobalt replacement were available for direct comparison.',9.5,13.6,grey,maxlines=3)
rule(44,648,568)
small(667,'Scope of the result')
para(44,685,522,'The combined rule was evaluated retrospectively. Removing 5,184 order repeats and 118 additional duplicate calculations left 6,794 inputs. The worst replacement was below 0.315%. Retained answers were allowed 10% and reached 9.99678%. Real V72 remains on hold.',9.8,14.5,ink,maxlines=4)
end()

page(2,'Equation sheet','One known total handles unequal pairs',
     'Use a complete set of oriented pairs whose sums are zero or a signed coordinate unit. The score approximation, mass, fit and all 64 returned BF16 words must refer to the same input.')
small(154,'01     The exact output test')
mathline(187,r'y=\frac{\sum_i m_i e^{s_i}V_i}{16\sum_i m_i e^{s_i}},\quad z=Z/2^{133},\quad \|y-z\|\leq\|y\|/p\ \Longleftrightarrow\ \|(p^2-1)y-p^2z\|\leq p\|z\|',16)
para(44,221,524,'Use p = 10 for the original and p = 200 for a replacement after rounding. A strict miss must be proved before changing any word. At a zero target only a zero vector passes.',9.7,14,grey,maxlines=2)
rule(44,252,568)
small(274,'02     The missing direction')
mathline(303,r'n=\sum_i m_i,\quad U=\sum_i m_i V_i,\quad P_i=\left\lfloor 2^{85}\sum_{q=0}^{30}s_i^q/q!\right\rfloor,\quad r=P-f',15.4)
mathline(339,r'\delta_k=V_i+V_j,\quad d_k=m_i-m_j,\quad c_k=m_i r_i-m_j r_j,\quad \mathcal{E}_k=2V_i-x_k',15.7)
mathline(368,r'L=\max(1,d^\top d),\qquad a=d^\top c,\qquad M=\mathcal{E}^\top d=2U-2\sum_k m_j\delta_k-\sum_k d_k x_k',15.2)
para(44,399,524,'Here k indexes a pair (i, j). Use the pair sum for x or store a four-bit approximation to the first member’s doubled coordinates. The weighted total U determines M exactly.',9.7,14,grey,maxlines=2)
box(44,433,524,130,tint)
text(57,452,'03     PROJECT BEFORE BOUNDING',8.4,'BD',teal)
mathline(479,r'2Ln\sum_i m_i P_iV_i=H+J,\qquad J=n\mathcal{E}^\top(Lc-ad)',16,width=483,col=teal)
mathline(513,r'H=2Ln\sum_i m_i f_iV_i+2Ln\sum_k m_jr_j\delta_k+nL\sum_k c_kx_k+naM',15.1,width=487)
mathline(543,r'|t^\top J|^2\leq n^2(Lc^\top c-a^2)\ t^\top\!\left(L\mathcal{E}^\top\mathcal{E}-MM^\top\right)t',16.3,width=485)
small(591,'04     Pay for the exponential approximation')
mathline(624,r'|s_i|\leq3,\qquad |2^{85}e^{s_i}-P_i|\leq 1+\left\lceil\frac{32\cdot2^{85}\cdot3^{31}}{29\cdot31!}\right\rceil=3{,}206{,}557',16)
para(44,661,522,'The receiver charges the original centered value covariance for the exponential remainder. It rounds radii outward and checks the sign before squaring. Missing evidence leaves the result unresolved. The full derivation, integer widths and counterexamples are in METHOD.md and masscheck/.',9.9,14.6,grey,maxlines=4)
end()

page(3,'Information limit','Identical summaries, opposite answers',
     'A certificate can only use information that survived preparation. Two different input streams can agree in every stored numerical field while their exact attention vectors point in opposite directions.')
small(153,'A concrete pair with unit masses')
para(44,173,523,'Take k = 7 or 8. For each j from 0 through k, use both signs σ and repeat each row by its binomial coefficient. Set the first major key to j − floor(k/2) and the rest to zero. The score is that key divided by 32. Output coordinates start at index zero.',9.8,14,grey,maxlines=3)
mathline(230,r'\chi=(-1)^{k-j},\quad \sigma,\tau\in\{-1,+1\},\quad V=\left(16\sigma,16\sigma,2\sigma\chi,\frac{29\sigma+3\tau\chi}{2},0,\ldots,0\right)',15.7)
para(44,261,522,'The two streams choose opposite values of τ. The alternating term vanishes against every polynomial of degree at most six. The earlier coordinates keep the order fixed. The same three-bit codes, full covariance, residual matrix and D64 moments survive.',10,14.6,grey,maxlines=3)
box(44,311,524,159,tint)
mathline(339,r'y_\tau=\tau\,\frac{3}{32}\tanh(1/64)^k\, e_3,\qquad y_+=-y_-\ne0',19,width=483,col=teal)
rule(102,387,510,col=quiet,w=.85)
for x in (135,477):
    box(x-17.1,379,34.2,16,'#91CFC0');dot(x,387,4,teal)
dot(306,387,3,ink)
for x,v in [(135,'−t'),(306,'0'),(477,'+t')]:text(x,408,v,10,'BD',ink,'c')
text(306,430,'The shaded intervals are the two allowed 10% ranges.',9.1,'SB',grey,'c')
mathline(450,r'\min_z\max_{\tau=\pm1}\ \|z-y_\tau\|/\|y_\tau\|=1',15.5,width=493)
heading(504,'Why a shared answer must fail')
para(44,526,520,'Their separation is twice the target norm. The triangle inequality forces at least one relative error to reach 100%. Zero attains that limit. A sound 10% receiver must withhold a shared answer or consult additional evidence.',10.2,15,grey,maxlines=3)
rule(44,574,568)
small(596,'A second example with both targets pointing the same way')
mathline(623,r'11\cdot13=143<144=9\cdot16,\qquad \frac{16-13}{16+13}=\frac{3}{29}>10\%',17)
para(44,657,522,'For aligned targets in ratio 16 to 13, even the best common real answer fails. The independent review verified 19 indistinguishable input pairs by direct field comparison. Extra data attached at preparation can distinguish them. The limitation is specific to the retained summary.',9.9,14.5,grey,maxlines=4)
end()

page(4,'Engineering choices','The cost of a safer answer',
     'On four difficult streams, the old method withheld 23 of 288 answers. The revised method retained all three accurate originals among them and replaced the 20 misses.')
small(152,'CPU time for 288 queries, including stream preparation')
for j,(name,tm,desc,col) in enumerate([('Earlier policy',11.147,'265 delivered',amber),('Pair sums',9.192,'288 delivered',navy),
        ('Coded pairs',6.393,'288 delivered',teal),('Full raw scan',1.003,'288 delivered',grey)]):
    y=181+31*j
    text(45,y,name,10,'SB',ink)
    box(145,y-10,235,12,'#E7EBE9')
    box(145,y-10,235*tm/11.147,12,col)
    text(443,y,('%.3f s'%tm),10,'BD',col,'r')
    text(565,y,desc,9.6,'OS',grey,'r')
para(44,305,524,'Medians of four rotations on a shared Cloud CPU. Global lookup builds, file writes and independent checking are separate. The full scan is the best measured option when raw values are cheap to read. The existing D64 bank alone costs 6,748,560 serialized bytes.',9.7,14,grey,maxlines=3)
rule(44,358,568)
heading(385,'How far can a 64-byte dictionary go?')
para(44,407,522,'For structured cancellations, a short record can preserve exact weighted totals per key. The receiver checks the frame at preparation and only consults it after a refusal. The 64-byte budget was an experimental choice.',10,14.8,grey,maxlines=3)
table(477,['Separate stress panels','Cases','Returned','Withheld','Bytes needed'],[49,292,372,451,560],
      [('Constructed controls','34','34','0','5–27'),('Varying output width','36','36','0','7–18'),('Several directions','36','36','0','7–58'),
       ('Final reserved test','36','24','12','8–170')],3,22)
para(44,595,520,'The first three panels informed development. On the final panel, the preceding representation recovered 15 cases and the revised dictionary recovered 24. The 12 refusals required 74–170 bytes under the tested encodings. Full-data verification resolved all 36.',9.8,14,grey,maxlines=3)
box(44,649,524,72,sand)
text(56,671,'Recommendation',10.2,'BD',amber)
para(56,690,499,'Keep the dictionary optional. None of the 168 main presentations fit. Page 6 tests a different way to spend those 64 bytes, using the coordinate bins already in memory.',9.8,14.4,ink,maxlines=2)
end()
page(5,'Matched comparison','The original 385, revisited',
     'Astra’s sheet left 385 originals for a second decision. We matched every case and all 64 words, then separately counted proofs that kept an answer and proofs that justified changing one.')
small(152,'01     How many final certificates fit?')
table(189,['Up to this many terms','Kept','Proved wrong and replaced','Larger proof needed'],[49,248,419,561],
    [('0','324','0','61'),('16','333','11','41'),('32','333','22','30'),
     ('64','333','24','28'),('96','333','39','13'),('128','335','50','0')],5,22)
para(44,353,523,'Astra’s original proofs reached 320 terms. With more stored data we kept all 1,678 good originals and corrected the other 50. All 288 sensitivity cases also fit in either order. Zero terms can still require reading keys, moments and a coded table.',10,14.5,grey,maxlines=3)
rule(44,401,568)
small(423,'02     A proof limit applied to new data')
heading(453,'Shorter proofs sometimes cost more')
table(492,['Policy','Cases','Kept','Replaced','Withheld','Attempted terms'],[49,221,292,372,447,562],
    [('Earlier, wider','6,912','6,580','332','0','29,297'),('Earlier, 128','6,912','6,580','332','0','34,127'),
     ('New, wider','1,728','1,553','175','0','14,689'),('New, 128','1,728','1,553','173','2','21,128')],3,22)
para(44,612,524,'The two withheld originals had errors just over 10%. A later search found 128-term proofs using 512 and 2,688 attempted terms. Those repairs are retrospective. The original two refusals remain in the table.',9.8,14,grey,maxlines=3)
box(44,658,524,68,sand)
text(56,678,'One last test at high gain',10.2,'BD',amber)
h=json.loads((root/'live/high.json').read_bytes())['case_ids']
delivered=lambda method:h['n']-h[method]['actions'].get('HOLD',0)
para(56,697,498,'On 288 additional cases, the guarded 128-term rule returned %d answers and the wider rule returned %d. All retained and changed vectors were checked after rounding.'%(delivered('bounded'),delivered('wide')),9.6,14,ink,maxlines=2)
end()
def storage():
    d=json.loads((root/'conditioncheck/run/summary.json').read_bytes())
    assert d['stress']['latest']=={'HOLD':6,'replaced':102} and d['ordered_pairs']==144
    page(6,'Storage and recovery','What the bank remembers',
        'A query can avoid the original value rows while retaining enough information to reconstruct each exact weighted total. Two independent decoders demonstrated this on the main benchmark.')
    small(153,'01     The rank test')
    para(44,176,522,'Group identical scalar keys, then solve for one weighted value vector per key. The stored feature matrix had full rank on all 168 presentations, including repeated orders. The 71,232 physical positions collapsed to 71,228 key positions. Both decoders matched all 4,558,592 weighted coordinates.',10.1,14.7,ink,maxlines=4)
    table(257,['Value data per presentation','Minimum bytes','Median bytes','Maximum bytes'],[49,356,455,561],
        [('Serialized D64, including mass','6,748,560','6,748,560','6,748,560'),
         ('Selected moment residues','2,691','21,507','25,042'),
         ('Direct grouped totals','2,624','20,992','20,992')],2,23)
    para(44,357,522,'The smaller formats assume known keys and masses. Their counts exclude the common index, side tables, scratch space and certificates. Direct totals were simpler and smaller. The full-rank decoder declined all 14 deliberately deficient designs, including the opposite targets on page 3.',9.9,14.3,grey,maxlines=4)
    rule(44,412,568)
    small(437,'02     A second use for the extra 64 bytes')
    heading(466,'Store what the coordinate bins leave out')
    para(44,489,523,'Reusing existing codes recovered all 12 refusals on page 4 after inspection. We then fixed the new rule and tested 108 further strict misses. The 36 additional zero controls passed unchanged.',10.2,14.8,ink,maxlines=3)
    table(555,['New cancellation test','Corrected','Withheld','Accurate originals lost'],[49,309,395,562],
        [('Earlier dictionary','36','72','0'),('Bin-aware record','102','6','0'),('Full data','108','0','0')],1,22)
    box(44,650,524,73,sand)
    text(56,672,'Where the new record still falls short',10.2,'BD',amber)
    para(56,691,500,'Two streams needed 68 and 66 additional bytes. Each accounted for three refusals. No main presentation fit the budget. Exact recovery can require a full scan.',9.6,14,ink,maxlines=2)
    end()
storage()
C.save()
