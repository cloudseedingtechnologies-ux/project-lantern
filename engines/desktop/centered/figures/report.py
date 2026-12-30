"""Build a presentation PDF for this fixed RC. ReportLab is optional for numerical replay."""
from pathlib import Path
import sys,math,csv,os
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
root=Path(__file__).resolve().parents[1]
W,H=612,792
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Centered-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | Seven bins at the boundary')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Finite certificates, paired examples and the measured costs of a shorter decision')
def rect(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def dot(x,y,r,col):
    c.setFillColor(HexColor(col));c.circle(x,H-y,r,stroke=0,fill=1)
def line(x,y,u,v,col=edge,th=0.7):
    c.setLineWidth(th);c.setStrokeColor(HexColor(col));c.line(x,H-y,u,H-v)
def text(x,y,s,size=10.8,font='reg',col=ink,align='l',maxw=None):
    assert ';'not in s and ':'not in s and all(ord(ch)not in range(8208,8214)for ch in s),s
    w=pm.stringWidth(s,font,size)
    if maxw and w>maxw:raise ValueError((num,s,w,maxw))
    a=x if align=='l'else x-w if align=='r'else x-w/2
    if a<0 or a+w>W:raise ValueError((a,w,s))
    c.setFillColor(HexColor(col));c.setFont(font,size);c.drawString(a,H-y,s)
def par(x,y,w,s,size=11.4,lead=16,col=sub,font='reg',end=None):
    lines=simpleSplit(s,font,size,w)
    for j,t in enumerate(lines):text(x,y+lead*j,t,size,font,col,maxw=w+.01)
    b=y+(len(lines)-1)*lead
    if end and b>end:raise ValueError((num,s,b,end))
    return b
def tab(y,widths,head,vals,mark=(),alert=(),rh=26,sz=10.6,first=1):
    assert sum(widths)==524
    rect(44,y,524,25,ink)
    def row(at,vs,header=False,bold=False,bad=False):
        assert len(vs)==len(widths)
        x=44
        for j,(w,v)in enumerate(zip(widths,vs)):
            isleft=j<first
            text(x+9 if isleft else x+w-9,at,str(v),9.4 if header else sz,
                 'bold'if header or bold or bad else 'reg',white if header else rust if bad else main if bold else ink,
                 'l' if isleft else 'r',w-16)
            x+=w
    row(y+16,head,True)
    for i,r in enumerate(vals):
        z=y+25+i*rh
        rect(44,z,524,rh,wash if i in mark else soft if i in alert else fog if i%2==0 else white)
        row(z+rh*.65,r,False,i in mark,i in alert)
    line(44,y+25+rh*len(vals),568,y+25+rh*len(vals))
def tag(x,y,s,col=main):text(x,y,s,9.3,'bold',col)
def title(y,s):text(44,y,s,16,'sb',ink,maxw=524)
def bar(x,y,w,h,f,color=main):
    rect(x,y,w,h,dim);rect(x,y,w*f,h,color)
def call(y,h,label,s,bad=False):
    rect(44,y,524,h,soft if bad else wash);rect(44,y,3,h,rust if bad else main)
    tag(59,y+20,label,rust if bad else main)
    par(59,y+40,493,s,11.3,15.3,ink,end=y+h-9)
def start(n,chapter,name,desc):
    global num
    num=n
    c.bookmarkPage('p'+str(n));c.addOutlineEntry(name,'p'+str(n))
    rect(0,0,W,6,main)
    tag(44,34,'LANTERN    /    DESKTOP    +    CENTERED    1.0.0')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 04',9,'bold',main,'r')
    c.showPage()

start(1,'Scope   /   Exact 10%','How far the proof reaches',
      'The seven-bin reader now has a conditional decision guarantee on 59,773 signed query ticks. It includes every integer from -4,396 through +4,396. The remaining certified ticks are scattered.')
rect(44,170,524,88,ink)
for x,note,desc in [(60,'59,773','SIGNED TICKS'),(231,'39,848','EXAMPLE PASSES'),(406,'19,925','EXCLUSIONS')]:
    text(x,212,note,25,'sb',white)
    tag(x,237,desc,light)
title(292,'The same reader, with stronger offline evidence')
tab(313,[199,101,101,123],['Certificate set','Positive','Signed','First gap'],[
    ('Desktop sign study','1,452','2,905','113'),
    ('Astra modified rows','1,520','3,041','127'),
    ('Integer row proof','27,645','55,291','3,823'),
    ('Small quotient boxes','28,973','57,947','4,097'),
    ('Wider odd factors','29,855','59,711','4,177'),
    ('Larger offline check','29,886','59,773','4,397')],mark=(5,),rh=26)
par(44,521,524,'For each positive tick T, the query equals T divided by 2^149. Negative queries reverse the seven bins. Zero is checked separately. The largest positive tick is 2^85. The signed column counts distinct ticks, including zero.',end=581)
par(44,601,524,'The proof concerns every legal bank under the stated arithmetic and reader assumptions. A separate physical sweep used just one example per tick and reproduced all 3,825,472 proposed word positions.',end=642)
call(661,65,'WHY THE COUNT STOPS','The offline search hit its work allowance at 4,397. Four targeted calls at the two signs of that tick succeeded. The universal guarantee there is still open.',True)
end('Sources  /  tables/coverage.csv, tables/signed_ticks.csv and near/edge_more/receipt.json')

start(2,'Proof   /   Receiver assumptions','What a certificate must prove',
      'A legal input contains up to 65,536 tokens, seven slopes and 64 BF16 coordinates of magnitude at most one. Binary weight exponents range from -144 through zero. Subnormals are preserved.')
tag(44,176,'01    ROUND EACH COORDINATE')
par(44,199,524,'A polynomial of degree at most six compares a coordinate to a BF16 midpoint. Exact identities use ties to even. For the remaining comparisons, integer relations and a strict separation bound rule out a midpoint ambiguity.',end=253)
line(44,269,568,269)
tag(44,297,'02    TEST THE ACTUAL VECTOR')
par(44,320,524,'Let D be positive mass, N the weighted numerator and Z the nearest vector. All values use least BF16 units. With X the exponential of the query, use the exact sign of the degree-12 polynomial below.',end=368)
rect(44,385,524,48,wash)
text(306,415,'F(X) = ‖N(X)‖² - 100 ‖N(X) - D(X)Z‖²',14,'mono',ink,'c',480)
par(44,458,524,'Zero or a positive sign accepts Z. A strict negative proves impossibility because coordinatewise nearest rounding minimizes squared error. An exact zero target can only accept the zero vector.',end=508)
line(44,526,568,526)
tag(44,553,'03    CHECK THE TRANSFER TO THE CODE')
par(44,576,524,'The audit checks the frozen source and table digests, signed shifts, clipping, series order and decision order. The last 31 positive ticks also passed a second verifier that examined 10,713,911 candidate positions.',end=626)
call(649,77,'BOUNDARY OF THIS RESULT','The guarantee assumes exact integer arithmetic and the pinned tables. It does not cover uncontrolled inputs, a modified router, native overflow or the separate scalar-key problem.')
end('Proof  /  near/centered_proof/PROOF.md and near/transfer_audit/AUDIT.md')

start(3,'Stress test   /   Raw evidence','Identical rounding, opposite answers',
      'Both members of a pair use 47,264 tokens. They share their slopes, weights, counts, denominator and unique nearest vector. A change in the signed numerator puts them on opposite sides of 10%.')
tag(44,179,'HOW CLOSE TO THE LINE')
par(44,201,524,'Each entry e means the absolute gap from 10% lies strictly between 2 raised to -(e+1) and 2 raised to -e. Larger e means a smaller gap. The columns show different physical inputs at the same tick.',end=254)
tab(272,[150,125,125,124],['Absolute tick','Pass  e','Exclude  e','In proof set'],[
    ('1','5,800','5,718','Yes'),
    ('127','5,520','5,453','Yes'),
    ('3,823','5,324','5,266','Yes'),
    ('4,176','5,334','5,269','Yes'),
    ('4,177','5,319','5,261','Yes'),
    ('4,397','5,316','5,259','No'),
    ('65,537','5,160','5,110','No')],mark=(4,),alert=(5,6),rh=24)
title(501,'What the 108 matched probes showed')
par(44,525,524,'All 108 direct intervals at 4,800 bits straddled zero. The earlier signed reader gave 52 passes and 52 exclusions, with four holds. Centering produced 54 of each, resolving both signs at tick 65,537.',end=580)
par(44,599,524,'The checks include direct norms from the raw streams, an 8,192-bit sign check and an adaptive oracle. Selected probes overlap the sweep. Counts cannot be added as independent samples.',end=648)
call(657,69,'PRACTICAL RULE','Require both rounding evidence and a margin proof. Matching words and matching weights alone cannot settle a relative-error claim.')
end('Evidence  /  near/bank_trials/probes.md, exact.json, paired.json and edge_pairs.json')

start(4,'Cost   /   Synthetic CPU study','Keep the order-56 backup',
      'All 768 requests retained their 64 words and classifications. The reader delivered 600 and excluded 168. A shorter early check helped, but dropping the order-56 check made other controls more expensive.')
title(182,'Products used by the sign certificate')
scale=507661
for j,(s,v) in enumerate([('Full recurrence',507661),('Defer until needed',274522),('Check at 40 and 56',88263),('Guard at 40, 54 and 56',87129),('Guard with shared powers',36504)]):
    y=211+28*j
    text(44,y,s,10.6,'bold'if j==4 else'reg',main if j==4 else ink)
    bar(211,y-9,275,9,v/scale,main if j>=2 else blue)
    text(568,y,f'{v:,}',10.6,'bold',ink,'r')
par(44,360,524,'Of 270 calls requiring the series, 189 finished at order 40. The improved bound settled all 81 retries at 54. Constructed order-55 and order-56 contacts still needed the next check. An order-64 control exercised the full fallback.',end=420)
title(448,'The saving depends on how work is counted')
tab(467,[187,117,114,106],['Schedule','Products','Word pairs','CPU ms'],[
    ('40 and 56','88,263','868,024','18.01'),('Guard','87,129','853,097','17.24'),
    ('Shared powers','36,504','466,663','17.12')],mark=(2,),rh=23)
par(44,585,524,'Sharing powers saved 58.64% of product slots but added 117,828 additions, subtractions and shifts. The largest shorter operand grew from 69 to 609 bits. Seven Python timing rounds overlapped.',end=633)
call(649,77,'RECOMMENDATION','Preserve the final fallback and test wide multiplication costs before adopting shared powers. This experiment covers only the certificate step. Real V72 stays on hold.',True)
end('Cost  /  tables/products.csv, tables/kernel.csv and near/ladder_check/ARGUMENT.md')
c.save()
