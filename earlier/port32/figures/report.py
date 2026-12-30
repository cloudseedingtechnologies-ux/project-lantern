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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Port32-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | One record at the boundary')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('The scalar Lantern tests, independent checks and tradeoffs of an extra signed field')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    PORT32    1.0.0')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 06',9,'bold',main,'r')
    c.showPage()

start(1,'SYNTHETIC   /   EXACT 10%','One record at the boundary',
'The Reserve reader settled every case in this study. It kept all of Port32’s earlier answers byte for byte and used a single 512-byte record per query.')
rect(44,170,524,87,dark)
for x,v,k in [(62,'6,178','DELIVERED'),(250,'318','PROVEN IMPOSSIBLE'),(454,'0','HELD')]:
    text(x,212,v,27,'ser',white)
    tag(x,236,k,light)
title(289,'How to read those counts')
par(44,313,521,'Each input contains 2,048 rows. There are 32 possible queries and four BF16 output words. We saw 6,496 distinct pairs of raw input bytes and query. Some inputs deliberately share data, signs, order variants or the same construction.',end=360)
tab(388,[184,78,94,90,78],['Sample','Calls','Delivered','Excluded','Held'],[
    ['Historical','2,944','2,932','12','0'],['Original trial','256','233','23','0'],
    ['Same trial, all queries','2,048','2,019','29','0'],['Synthetic controls','608','585','23','0'],
    ['Two marked draws','512','316','196','0'],['Four focused sets','384','326','58','0']],mark=(2,))
par(44,598,522,'The all-query sweep includes the original 256 calls. Count them once. The focused sets are Witness, Low, Higher and Apex. Both marked draws use a related family.',end=635)
call(654,72,'WHAT THE TOTAL MEANS',
'We tested 23 methods on the same records. Reserve came later in development. These results apply to the tested inputs and do not prove coverage of all legal streams.',True)
end('Evidence   /   tables/headline.json, tables/overlap.csv and tables/methods.csv')
start(2,'BASELINES   /   FOUR CALLS PER STREAM','What the frozen trial established',
'An independent designer supplied a generator. We fixed the first 18 methods and judge before one draw of 64 streams. The last two rows show later work on that same draw.')
tab(177,[124,66,66,53,108,107],['Reader','Yes','No','Hold','Query credits','Non-nearest'],[
 ['H-Tight','140','0','116','2,080,923','52'],['S31','208','0','48','913,477','50'],
 ['Astra13','232','0','24','529,741','28'],['Local13','232','0','24','557,796','27'],
 ['MixU','233','23','0','307,616','0'],['Swift','233','23','0','926,335','0'],
 ['Round32','233','23','0','37,147','154'],['Shelf32','233','23','0','33,585','0'],
 ['Port32','233','23','0','36,992','0'],['Guarded','233','23','0','37,020','0'],
 ['Reserve','233','23','0','37,020','0']],mark=(7,8),rh=23.6)
title(491,'One new delivery and 23 exclusions')
par(44,516,522,'Astra13 delivered 232 valid vectors and withheld 24. Port32 kept every successful request, changed 28 vectors and resolved the remaining cases. Compared with Astra13, it spent 93.02% fewer numerical query credits. Shelf32 spent fewer still.',end=568)
par(44,598,522,'Non-nearest counts valid deliveries that differ numerically from the nearest-even vector. We count a change in the sign of zero separately. Port32 had two such changes.',end=631)
call(654,72,'WHY KEEP SHELF32 IN THE TEST',
'Shelf32 occupies eleven records and reads one. The compact family uses one record in total. Both reserve the same logical memory in this experiment.')
end('Evidence   /   tables/changes.csv, controls/adsecond.out and records/jtrial/ledger.csv')
start(3,'FAILURE ANALYSIS   /   MARKED ADDRESSES','The same packet can hide a miss',
'Two streams have the same weighted numerator. Only the multiplicities change. Port32 stores identical bytes for both, even though their best possible verdicts differ at query +1.')
tag(44,186,'THE MARGIN IN SQUARED UNITS OF THE SMALLEST BF16 STEP')
rect(44,202,524,48,wash)
text(306,231,'M = ||Y||² - 100 ||Y - K||²',14,'mono',ink,'c')
par(44,276,520,'Here Y is the exact mean in those units. Both streams have the unique nearest numerical vector K = (1, 0, 0, 0). A nonnegative margin passes. A negative upper bound on M rules out every BF16 vector.',end=322)
tab(348,[108,250,72,94],['Stream','Integer enclosure of 2^256 M','Port32','Trim32'],[
 ['mass0','[829775351, 829775352]','Hold','Deliver'],['mass1','[-846445666, -846445665]','Hold','Exclude']],mark=(0,),alert=(1,),first=2)
title(467,'What survives in a spare byte')
for i,(key,s) in enumerate([
 ('TRIM32','Remove redundant sign bytes from the marked fields. Spend the freed space on lower bits of the original rational quotient.'),
 ('GUARDED','Also compress ordinary fields. Skip weaker tests when a half-integer check proves the rounded vector stays fixed. Otherwise retain the full sequence.'),
 ('RESERVE','After a complete but uncertain vote, read a signed correction derived from a more accurate sum. Recompute the test on the new interval.')]):
    y=501+53*i
    tag(44,y,key)
    par(146,y,420,s,10.9,14.7,end=y+33)
call(666,62,'TWO DIFFERENT OBLIGATIONS',
'Nearest rounding minimizes error. A separate interval test must still certify that error.')
end('Witness   /   near/marked_probe/README.md, near/trim/SPEC.md and near/trim_s/SPEC.md')

start(4,'TRIALS   /   TWO FIXED DRAWS','Which repairs carried over?',
'We used two separate seeds with the same design. Each draw covered 32 related pairs, four queries per stream. Trim32 was fixed for the first draw. Guarded was fixed for the next.')
title(184,'All 256 requests in each draw')
tab(204,[114,86,67,67,66,124],['Draw','Reader','Yes','No','Held','Query credits'],[
 ['First','Port32','135','71','50','46,595'],['First','Trim32','151','93','12','57,061'],
 ['First','Sequential','158','98','0','59,390'],['First','Guarded','158','98','0','51,122'],
 ['Second','Port32','132','74','50','46,694'],['Second','Trim32','150','94','12','57,124'],
 ['Second','Sequential','158','98','0','59,388'],['Second','Guarded','158','98','0','51,004']],first=2,mark=(1,7))
par(44,464,522,'Green marks the compact refinement under test on each draw. Guarded kept all earlier conclusive results and every delivered word on the second draw. It required fewer credits in 50 calls and more in 78 than Sequential.',end=507)
title(545,'Which decisions did Guarded add?')
for i,(lab,y,n) in enumerate([('First draw',7,5),('Second draw',8,4)]):
    yy=580+i*34
    text(44,yy,lab)
    rect(148,yy-12,25*y,15,main)
    rect(148+25*y,yy-12,25*n,15,rust)
    text(148+12.5*y,yy-1,f'{y} deliveries',9.5,'bold',white,'c')
    text(448-12.5*n,yy-1,f'{n} exclusions',9.5,'bold',white,'c')
    text(567,yy,'12 resolved',10.3,'bold',ink,'r')
call(653,73,'THE COMPARISON CHANGES WITH THE BASELINE',
'Shelf32 also settled every case here. On the second draw it cost 46,137 credits. Both Shelf32 and Guarded held at four later precision tests.',True)
end('Draws   /   near/trim/draw.json, near/trim_s/draw.json, tables/methods.csv and tables/changes.csv')
start(5,'PRECISION   /   RAW-ROW RECHECK','When a single byte falls short',
'The two Higher streams and two Apex streams came from a deliberate search near the accuracy boundary. Every stream has the same nearest vector at +1. Each pair splits on feasibility.')
tab(167,[148,80,88,88,120],['Across 128 calls','Yes','No','Hold','New votes'],[
 ['Guarded','120','4','4','0'],['Extra338','121','5','2','2'],['Reserve','122','6','0','4']],mark=(2,))
title(307,'The two Apex inputs')
par(44,333,524,'The compact summary had nine spare bytes per marked coordinate. The last attempt used 400 fractional bits. Both input streams had been unresolved at 338 bits.',end=368)
tab(390,[88,226,100,110],['Input','Enclosure of 2^360 M','Decision','Credits'],[
 ['Apex 0','[-13674308, -13674307]','Exclude','535'],['Apex 1','[64330717, 64330718]','Deliver','442']],first=2,alert=(0,),mark=(1,))
title(510,'Why the correction must be signed')
par(44,536,524,'Recomputing a ratio at higher precision can cross a rounding boundary. Two separate controls produced a negative residual and a positive residual larger than 2^78. A signed 80-bit field fits both. Unsigned append-only digits would be unsafe.',end=587)
par(44,612,524,'A separate implementation rebuilt the boxes and verdicts directly from the raw rows. It also exercised all ten nonzero residual widths on generated controls.',end=646)
call(662,65,'A LIMIT ON THE CLAIM',
'No test here proves every possible stream is decidable. Layout and precision remain finite.',True)
end('Evidence   /   near/marked_probe/apex, near/reserve_review/optional.json and tables/retries.csv')
start(6,'COST   /   ONE CLOUD CPU PER RUN','Charge for building the summary',
'Each bar includes building 64 summaries and processing 256 calls in the second marked draw. We measured five rotating rounds after warmup. The public tables were already loaded.')
title(181,'Median process time on the second draw')
for i,(s,amount) in enumerate([('Shelf32',317.68),('Guarded',326.81),('Extra338',420.99),('Reserve',584.75),('Swift',1225.83)]):
    y=212+i*27
    text(44,y,s,10.3)
    bar(147,y-10,324,9,amount/1225.83,main if i in (1,3)else blue)
    text(567,y,f'{amount:,.1f} ms',10.5,'bold',ink,'r')
par(44,360,521,'Reserve paid for a stronger sum during setup on all 64 streams. No query on this draw needed it. Median setup alone was 539 ms, compared with 281 ms for Guarded.',end=396)
title(431,'An improvement that keeps the bytes identical')
par(44,457,522,'Positive and negative queries can share the sum and difference of the integer weights at opposite keys. This retains asymmetric rounding. On 1,203 streams, all six implementations produced identical compact Port32 summaries.',end=502)
tab(523,[207,110,100,107],['Setup on original trial','Minimum','Median','Maximum'],[
 ['Frozen Port32','233.05 ms','239.62 ms','253.69 ms'],['Paired bytes','132.45 ms','138.39 ms','142.54 ms']],mark=(1,))
par(44,627,520,'This separate setup-only comparison used seven rounds on the same 64 streams.',end=643)
call(656,71,'NEXT TEST',
'Try deferring the extra work until a query needs it. Charge for every extra record and retry. These are synthetic Python results. Real V72 stays on hold.')
end('Cost   /   tables/process_time.csv and controls/extensions.json. No GPU or model measurement.')
c.save()
