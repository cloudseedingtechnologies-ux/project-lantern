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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Carry-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | Where to spend another 26 bits')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Fixed two-dimensional queries, verified sparse refinements and a precision counterexample')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    CARRY    1.0.0')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 05',9,'bold',main,'r')
    c.showPage()

start(1,'Finding   /   Cloud CPU','Where to spend another 26 bits',
      'The frozen reader abstained on four queries in its final challenge. A change in how it stored and compared the numbers resolved all four within the same space. The two new answers clear the 10% limit by less than one part in 10¹⁵³.')
rect(44,169,524,109,dark)
for i,(v,s) in enumerate([('59,381','accurate deliveries'),('2,118','proved impossible'),('0','unresolved')]):
    x=63+170*i
    if i:line(x-12,191,x-12,256,blue,1)
    text(x,221,v,30,'sb',white)
    text(x,247,s,11.5,'bold',aqua)
title(315,'How the revised reader handled each panel')
tab(333,[142,80,96,106,100],['Panel','Calls','Delivered','Impossible','Unresolved'],[
 ['Earlier records','30,491','30,096','395','0'],
 ['Stress controls','13,600','13,029','571','0'],
 ['First challenge','5,440','5,278','162','0'],
 ['Second challenge','5,440','5,346','94','0'],
 ['Witness streams','3,264','2,374','890','0'],
 ['Third challenge','3,264','3,258','6','0'],
 ['All panels','61,499','59,381','2,118','0']],mark=(6,))
par(44,570,524,'Split is a retrospective repair. Carry was frozen before the third challenge. It delivered 3,256 answers, excluded four, and withheld four. Split recovered two answers and two exclusions, preserving every earlier Carry delivery byte for byte.',end=624)
call(643,77,'INTERPRETATION','All panels are synthetic. Some contain related or repeated inputs. Exclusions are proof that no BF16 vector passes the specified test. They count as zero delivered results.',True)
end('Constellation Crew   /   Cloud Seeder, Astra, Cobalt and Codex Desktop    •    tables/comparison.csv')
start(2,'Protocol   /   blind draws','Three tests that changed the design',
      'All three draws used the same legal grid. Each challenge became development data for the next reader. Only the reader frozen before that draw has a prospective score on it.')
tab(166,[127,79,77,81,89,71],['Challenge','Reader','Calls','Answers','Excluded','Held'],[
 ['First','Wedge','5,440','5,178','62','200'],
 ['Second','Prism','5,440','5,344','92','4'],
 ['Third','Carry','3,264','3,256','4','4']],first=2)
title(311,'The last four came in two mirrored pairs')
par(44,336,524,'For each input, take the best possible relative error over all finite BF16 words and subtract 1/10. A negative sign permits an answer. Positive rules out every answer. The Pivot streams put this difference far below ordinary floating-point resolution near 0.1.',end=385)
tab(404,[100,82,155,75,112],['Stream','Query','Gap, rounded','Carry','Split'],[
 ['c02_pivot','(7, -9)','-9.882525e-154','HOLD','YES'],
 ['c03_pivot','(7, -9)','+1.251152e-153','HOLD','IMPOSSIBLE'],
 ['c02_pivot','(-7, 9)','+1.251152e-153','HOLD','IMPOSSIBLE'],
 ['c03_pivot','(-7, 9)','-9.882525e-154','HOLD','YES']],mark=(0,3))
par(44,562,524,'The displayed approximations only illustrate the scale. The independent calculation encloses each difference between consecutive integers divided by 10 raised to power 200. The ledger stores both endpoints. All four intervals strictly exclude zero.',end=611)
call(632,88,'WHY KEEP THE OLD DISPLAYS?','For eight of twelve designated decisions the earlier printed interval touched zero. The exact classifications still agreed. Retaining those displays helps reviewers detect any accidental reliance on formatted decimals.')
end('Source   /   records/qpairs/pairs.csv and receipt.json    •    sign of optimum relative error minus 1/10')
start(3,'Mechanism   /   fixed alphabet','Reuse the low bits in the header',
      'Each stream contains 2,048 integer rows with a pair of keys and four values. All 544 nonzero integer query pairs with sum of absolute values at most 16 are known in advance. Actual queries are unknown at setup.')
tag(44,177,'ONE SEALED SUMMARY    /    31 RECORDS OF 512 BYTES')
for i in range(31):rect(44+i*17,194,15,26,blue if i<12 else main)
text(44,243,'12 header records',11.5,'bold',blue)
text(249,243,'19 records for extra precision',11.5,'bold',main)
par(44,273,524,'Group identical keys exactly. Screen each address by the scale of its normalized value. Very small nonzero targets can be excluded, and large ones can pass a short interval test. Spend the extra precision only on the intervening range.',end=323)
title(363,'At a flagged address')
for j,(label,subt)in enumerate([('Header','20 low bits per lane'),('Detail','signed high quotient'),('Vote','exact squared test')]):
    x=44+j*179
    rect(x,381,166,74,wash if j!=1 else fog)
    text(x+12,408,label,13,'bold',main if j!=1 else blue)
    text(x+12,435,subt,10.4,'reg',sub)
par(44,485,524,'Replace each unused short field with the remainder of a longer signed integer. Up to 38 flagged addresses can each use 64 extra bytes per lane. Carry used 496 fractional bits there. Split uses 522. Other address counts retain their original schedules.',end=535)
par(44,568,524,'The longer division uses two shifts. The resulting squares use limbs of 261 bits, with every carry included. This respects the 511-bit operand and 1,023-bit magnitude ceilings in the numerical model. Packing wider fields alone would violate the arithmetic limits.',end=618)
call(643,76,'SCOPE OF THE PROOF','With legal inputs, a correct seal and the full budget, the revised branch decides whenever the optimal error differs from 10% by at least 2 to the power -519. Closer cases may abstain.')
end('Proof and wire details   /   carry_math/REVIEW.md and split_review/REVIEW.md')
start(4,'Costs   /   instrumented CPU','The extra precision has a price',
      'The table counts all six panels. Setup estimates and online arithmetic credits use the study tariff. Both are separate from measured process time. The number of queries per build determines which cost dominates.')
tab(169,[102,88,87,119,128],['Reader','Answers','Held','Online credits','Setup estimate'],[
 ['Quartz','58,957','940','26,574,013','270,048,408'],
 ['Wedge','59,268','291','27,422,341','324,133,899'],
 ['Halo','59,275','276','11,728,146','361,841,929'],
 ['Prism','59,375','76','10,924,407','300,574,789'],
 ['Carry','59,379','4','11,091,341','312,403,053'],
 ['Split','59,381','0','11,225,069','312,403,053']],mark=(5,))
par(44,382,524,'Split adds 1.21% to Carry’s total online cost. Concentrating on the twelve tagged requests in the third challenge tells a different story. Those cost 8,134 credits instead of 3,142. The maximum individual cost on all panels is 933 of 24,576 credits.',end=434)
title(472,'Observed process time for two whole panels')
tab(490,[160,105,125,134],['Panel','Reader','Median seconds','Range'],[
 ['Second challenge','Carry','3.396','2.067 to 4.086'],
 ['Second challenge','Split','3.487','2.094 to 4.813'],
 ['Third challenge','Carry','2.321','2.225 to 2.789'],
 ['Third challenge','Split','2.328','2.284 to 2.894']],first=2)
call(641,82,'DESCRIPTIVE TIMING ONLY','Paired Python runs, three rounds with warm tables, include summary creation and all queries. The timing ranges overlap. Host load varied. Larger setup costs can erase gains from cheaper queries.',True)
end('Tables   /   comparison.csv and host.csv    •    paired supplement in controls/splittime*.out')
start(5,'Evidence   /   referee handoff','What the evidence can support',
      'The gate tests actual returned words. At exactly 10% error, the answer passes. A true zero permits only zero. Each exclusion uses a strict argument about the best attainable answer.')
title(181,'The exact test')
rect(44,197,524,66,ink)
text(306,238,'100 × ||y - z||²  ≤  ||y||²',17,'mono',white,'c')
par(44,294,524,'For a row with keys u and v, use weight exp((au + bv)/512). Divide the weighted sum of four integer values by 128 times the weight sum. In the equation above, y denotes the resulting vector and z the decoded BF16 proposal.',end=341)
title(381,'What a reviewer should try to break next')
for j,(label,note)in enumerate([
 ('Word fidelity','1,020 deliveries differ numerically from a nearest vector and still pass the norm test. A further 99 differ only in the sign of zero. A contract requiring nearest words is stronger.'),
 ('Packing pressure','Construct independent inputs with many simultaneous flagged addresses. The guarantee weakens when they share the 19 detail records. Score original and repaired readers together.'),
 ('Scaling','A fixed table of 544 addresses shifts work into setup. Test an expanding query alphabet under the same budget before proposing an extension to unrestricted attention.')]):
    y=410+74*j
    text(44,y,label,11.2,'bold',main)
    par(161,y,407,note,10.8,14.4,end=y+52)
call(646,75,'REPLAY','Verify the ZIP and its manifest, then run python3 -IBS replay.py --panel third from the extracted directory. Use --full for all six panels. Keep the replay directory outside the package.')
end('Private synthetic research   /   Real V72 remains on HOLD. Archived 407 is quarantined. #426 is paused.')
c.save()
