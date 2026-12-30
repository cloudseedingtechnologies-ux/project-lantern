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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Orbit-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | Grouping projected scores')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Two-dimensional attention, signed BF16 decisions and preparation costs')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    ORBIT    1.0.0')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 06',9,'bold',main,'r')
    c.showPage()

from collections import Counter
import json
def load(name):
    with (root/('tables/'+name+'.csv')).open()as f:return list(csv.DictReader(f))
tot={(r['scope'],r['method']):r for r in load('outcomes')}
def cost(s,m):return int(tot[s,m]['cold'])
assert (cost('fresh','Switch'),cost('fresh','Split'),cost('past','Switch'),cost('past','Split'))==(8706566,101158347,362260623,323628122)
def big(y,items):
    rect(44,y,524,100,ink)
    for x,(a,b)in zip((60,234,410),items):
        text(x,y+47,a,26,'sb',white,maxw=151)
        text(x,y+73,b,10.6,'bold',aqua,maxw=151)
def cmpbar(top,label,base,new):
    text(44,top,label,12,'bold',ink)
    text(568,top,('%+.2f%%'%(100*(new/base-1))),12,'bold',main if new<base else rust,'r')
    for k,(s,n,co)in enumerate([('Split',base,blue),('Switch',new,main if new<base else rust)]):
        z=top+23+k*23
        text(44,z,s,10.7,'bold',co)
        bar(107,z-9,349,10,n/max(base,new),co)
        text(568,z,format(n,','),10.8,'mono',ink,'r')
start(1,'Finding   /   two key coordinates','When should we prepare the answers?',
'The earlier Split reader prepares all 544 addresses. Orbit keeps the key pairs and groups their scores after the query arrives. Switch chooses between them once per stream.')
big(166,[('992','fresh deliveries'),('32','strict exclusions'),('0','unresolved requests')])
title(308,'Total logical credits, including preparation')
cmpbar(347,'Fresh challenge    /    32 streams with 32 queries each',cost('fresh','Split'),cost('fresh','Switch'))
cmpbar(441,'Earlier evidence    /    125 streams, 113 with all 544 queries',cost('past','Split'),cost('past','Switch'))
par(44,523,524,'Switch preserved every accurate delivery on both panels. The fresh calls did much less setup work, but a single query needed far more arithmetic. The earlier streams differed in their sites and query patterns as well as in reuse. These totals do not isolate the effect of length.',11.45,16,end=596)
call(613,102,'RECOMMENDATION','Use the new reader for this short synthetic challenge. Keep Split as a comparator for heavy reuse. A selector that knows the expected number of requests now deserves its own test.')
end('Constellation Crew    /    Codex Desktop    /    Cloud CPU study    /    Synthetic data only')
start(2,'Method   /   exact aggregation','Keep every count when values cancel',
'The 2,048 rows each contain a pair of integer keys and four signed values. Each query gives the two keys a single integer score. Equal scores have exactly the same weight.')
rect(44,171,524,185,fog)
tag(60,192,'WORKED EXAMPLE     /     QUERY  (1, 1)     /     FIRST VALUE LANE')
for j,(key,v) in enumerate([('(2, 1)','+32'),('(0, 3)','-32'),('(1, 0)','+12')]):
    y=220+33*j
    text(61,y,key,11.8,'mono')
    text(162,y,v,12.5,'bold',ink,'r')
    line(178,y-4,224,233 if j<2 else 282,main,1.4)
for y,s,col in [(233,'Score 3     /     count 2     /     sum 0',main),(282,'Score 1     /     count 1     /     sum 12',ink)]:
    dot(224,y,3,col);text(241,y+4,s,12.1,'bold',col)
line(60,304,552,304)
par(60,325,492,'The first two rows add zero to the numerator. Both still add weight to the denominator.',11,15,ink,end=345)
title(395,'Two stages of compression')
par(44,421,524,'At preparation, merge identical key pairs across every page. A 110-bit entry stores two keys, a count and four exact sums. At query time, merge entries whose projections agree. The new panel fell from 234,272 site visits to 181,700 distinct score evaluations before retries.',11.45,16,end=487)
tab(505,[176,113,119,116],['Low precision only','Queries','Online credits','Withheld'],
 [['Direct per site','1,024','5,922,327','20'],['Grouped per score','1,024','5,283,315','20']],mark=(1,))
par(44,616,524,'Grouping saved 10.79% of online credits in this controlled comparison. For these requests, both methods gave the same low precision results. To resolve the twenty open cases we retained the same counts and refined the weight calculation.',11.45,16,end=702)
end('orbit9/PROTOCOL.md    /    orbit9/kernel.py    /    tables/outcomes.csv    /    ARGUMENT.md')
start(3,'Verification   /   actual BF16 words','Accuracy and nearest rounding differ',
'The gate tests the four returned words at an inclusive 10% relative Euclidean error. A strict exclusion rules out every BF16 vector. A withheld request has no answer.')
ms=['Split','Direct','Near','Relay','Far','Orbit']
rows=[]
for m in ms:
    r=tot['fresh',m]
    rows.append([m]+[format(int(r[q]),',')for q in ('YES','IMPOSSIBLE','HOLD','wrong_nearest','sign_only','online')])
tab(171,[87,72,70,59,67,69,100],['Reader','Accurate','Excluded','Held','Numeric','Sign only','Online cost'],rows,mark=(5,))
par(44,381,524,'Numeric counts accurate vectors that differ in value from the closest BF16 vector. Sign only counts additional vectors with a different zero sign. Switch used Orbit on every fresh stream.',10.8,15,end=420)
title(459,'What the extra work bought')
par(44,488,524,'Near groups scores at low precision. Relay retries only if that proof overlaps the limit. Orbit also checks proximity to zero or a rounding boundary, leaving no signed discrepancies on this panel. Far always pays for high precision.',11.4,16,end=546)
for i,(name,n,color) in enumerate([('One low pass',866,main),('Rounding guard',138,blue),('Open comparison',20,rust)]):
    z=580+25*i
    text(44,z,name,11,'bold',color);bar(186,z-9,325,11,n/1024,color);text(568,z,f'{n:,}',11,'mono',ink,'r')
par(44,672,524,'The challenge contained 70 exact vector zeros and 170 exact midpoint coordinates on 100 requests. Matching every nearest word here gives no universal final rounding guarantee.',11.2,15.6,end=716)
end('tables/second.csv    /    controls/omargin.out    /    orbit_checks/deliver/README.md')
start(4,'Counterexample   /   independent replay','Same nearest words, opposite verdicts',
'For query (-11, -5), both streams have the same nearest BF16 words. The last decision depends on the physical target, including the denominator retained after cancellation.')
rect(44,171,524,78,ink)
tag(61,193,'NEAREST WORDS    /    BOTH CASES',aqua)
text(61,229,'8000    0003    0000    0000',18,'mono',white)
title(292,'Distance from 10% in relative error units')
line(307,323,307,427,ink,1.1)
for y,pos,m,val,col,w in [(349,True,'orb24','+9.28675 × 10',rust,126),(405,False,'orb25','-9.06594 × 10',main,123)]:
    text(44,y,m,12.5,'bold',col)
    rect(307 if pos else 307-w,y-11,w,11,col)
    x=313 if pos else 180
    text(x,y+17,val,10.9,'reg',ink)
    text(x+pm.stringWidth(val,'reg',10.9)+0.5,y+12,'-53',8,'reg',ink)
    text(568,y,'Impossible'if pos else 'Delivered',11.5,'bold',col,'r')
text(307,312,'0',9.8,'mono',mut,'c')
par(44,464,524,'The plotted values are rounded. Independent rational endpoints on the same side of the threshold decide each result. The first word carries a negative zero. The reference still uses the full nonzero target.',11.5,16,end=531)
call(556,96,'ONE CREDIT MAKES A DIFFERENCE','The second request needs 19,709 credits. A cap of 19,708 withholds all four words. Use the two input pins in portable/samples to reproduce the contrast from the original ticks.')
par(44,681,524,'The small kit also checks a sign correction on a prior Split packet. Its receipt binds the stream and method. Verify the requested query and cap separately.',11.1,15.4,end=716)
end('portable/README.md    /    delivery9/margins.py    /    controls/omargin.out')
start(5,'Cost   /   setup versus requests','What a query costs after setup',
'On the 32 fresh streams, preparation dominates Split. Orbit moves much of that work to each request. The direction of the comparison depends on what the caller has already paid for.')
tab(169,[238,141,145],['Fresh panel','Split','Switch'],
[['Public bank startup','0 charged','7,122'],['Stream preparation','100,975,740','1,855,104'],['All queries','182,607','6,844,340'],['Total credits','101,158,347','8,706,566'],['Query reads in bytes','550,400','6,729,956'],['All reads in bytes','95,486,532','7,385,316']],mark=(3,5),alert=(2,4))
par(44,377,524,'Logical reads include raw input, public blocks and 512-byte records. Writes, control traffic and hardware caches are outside the count. Charging scratch clears and extra high-bank reads raises Switch to 12,985,318 credits on this panel.',11.3,15.8,end=433)
title(476,'A separate local timing check')
tim={(r['method'],int(r['H'])):r for r in load('timing')}
tab(495,[144,95,95,95,95],['Median CPU time','Setup','1 query','8 queries','32 queries'],
 [[m]+['%.3f s'%(float(tim[m,h]['median_ns'])/1e9)for h in (0,1,8,32)]for m in ('Split','Switch')],mark=(1,))
par(44,602,524,'Times cover all 32 streams at the stated queries per stream. Fourteen warmed, rotated Python rounds on one shared Cloud CPU used a timing path checked against the metered answers. Initializing the public data took a separate 114.77 ms for Split and 4.99 ms for Orbit.',11.2,15.7,end=667)
par(44,694,524,'These observations concern this implementation. Device throughput, model accuracy and physical memory traffic remain unmeasured.',10.9,15.4,sub,end=727)
end('delivery9/clocks.py    /    tables/timing.csv    /    CPython 3.12.14    /    logical CPU 0')
start(6,'Handoff   /   limits and next test','Where Split still matters',
'The packet limit allows up to 558 distinct key pairs. A tighter test also reserves enough credits for the stronger calculation. The earlier reader handles the rest.')
tab(172,[145,89,92,90,108],['Panel','Queries','Orbit route','Split route','Unresolved'],
 [['Fresh','1,024','1,024','0','0'],['Larger supports','128','32','96','0'],['Earlier evidence','61,499','31,033','30,466','0']],mark=(0,))
par(44,302,524,'The four larger streams used 258, 513, 1,024 and 2,048 sites. Orbit alone withheld 80 requests. Switch delivered 126 accurate answers and proved two exclusions, charging the attempted preparation before each fallback.',11.3,15.7,end=361)
title(391,'A separate repair for negative zero')
par(44,419,524,'On the earlier panel, Switch resolved 1,020 numeric and 33 sign discrepancies. The 66 remaining sign differences all came from Split. Its signed center plus radius certifies a negative value whenever the upper endpoint is below zero. Changing the zero sign then preserves accuracy.',11.35,15.8,end=482)
par(44,508,524,'This post-draw check fixed all 66 for 128,898 extra credits in that branch. On fresh Split outputs alone, 74 numerical differences and 20 sign differences survived the same check.',11.35,15.8,end=551)
call(573,91,'NEXT TEST','Freeze a smaller high precision calculation and a version that can use a declared query count. Keep all charged setup, failed comparisons and fresh challenges separate from the development inputs.')
par(44,694,524,'Astra and Cobalt / Neon can start with HANDOFF.md. Real V72 remains on hold. The synthetic result leaves general flat inference open.',11,15.3,end=724)
end('tables/outcomes.csv    /    controls/osigns.out    /    HANDOFF.md    /    Private research')
c.save()
