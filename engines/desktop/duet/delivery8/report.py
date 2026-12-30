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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Duet-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | Pairing query signs')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Bounded scalar attention, signed BF16 decisions and preparation costs')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    DUET    1.0.0')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 06',9,'bold',main,'r')
    c.showPage()

from collections import defaultdict
data=root if (root/'tables/headline.json').exists() else root/'stage'/'Lantern-Desktop-Duet-v1.0.0'
def table(path):
    with (data/path).open()as f:return list(csv.DictReader(f))
def xyline(vals,x,y,w,h,lo,hi,col,marks=()):
    old=None
    for i,v in enumerate(vals):
        a=x+w*i/(len(vals)-1);b=y+h-h*(v-lo)/(hi-lo)
        if old:line(*old,a,b,col,1.85)
        old=(a,b)
        if i+1 in marks:dot(a,b,3,col)
def axes(x,y,w,h,values,unit=1):
    for v in values:
        b=y+h-h*(v-values[0])/(values[-1]-values[0])
        line(x,b,x+w,b,edge)
        text(x-8,b+3,str(v),9,'reg',mut,'r')
    for t in [1,4,8,12,16,20,24,28,32]:
        a=x+w*(t-1)/31;line(a,y+h,a,y+h+3,edge)
        text(a,y+h+15,str(t),9,'reg',mut,'c')
def key(x,y,label,col):
    line(x,y-3,x+14,y-3,col,2.3);text(x+20,y,label,9,'bold',col)

import json
p={(r['method'],int(r['H'])):r for r in table('tables/prefix.csv')}
t={(r['method'],int(r['H'])):r for r in table('tables/timings.csv')}
def a(m,h,k='cold'):return int(p[m,h][k])
def ms(m,h):return int(t[m,h]['process_median_ns'])/1e6
def pct(m):return 100*(1-a(m,32)/a('EagerReuse',32))
z=json.loads((data/'tables/headline.json').read_bytes())
assert z['all_packets']==8875 and z['Union']['YES']==55315 and z['Union']['IMPOSSIBLE']==1485
assert [a(m,32)for m in ('Duet','Choose','EagerReuse')]==[2851185,2765121,4708107]

start(1,'Research brief','Pair the two signs of each query',
 'The same synthetic summary can serve 32 signed queries. Preparing opposite signs together saved work and preserved every byte of the original response packet.')
rect(44,159,524,142,dark)
tag(61,186,'PRIMARY COMPARISON    /    48 NEW STREAMS    /    ALL 32 QUERIES',aqua)
text(60,244,f"{pct('Duet'):.2f}%",39,'sb',white)
text(63,274,'fewer numerical credits',12,'bold',aqua)
line(276,203,276,277,mut)
text(298,220,'4,708,107   to   2,851,185',17,'sb',white)
par(298,245,254,'Includes public initialization, all 48 preparations and 1,536 signed decisions.',11.1,15,light,end=282)
title(343,'Where the saving comes from')
par(44,369,524,'The two signs use the same weights in reverse order. Fetch each pair once and extend a high-precision sequence only as far as either sign needs. The original online reader can still use one 512-byte record.',11.6,16,end=408)
tag(44,439,'TOTAL NUMERICAL CREDITS    /    LOWER IS BETTER')
for i,(m,col) in enumerate([('EagerReuse',mut),('Solo',blue),('Duet',main),('DuetLocal',rust)]):
    y=467+i*30
    text(44,y,m,10.9,'bold',ink)
    bar(139,y-11,338,12,a(m,32)/a('EagerReuse',32),col)
    text(568,y,f"{a(m,32):,}",11,'bold',col,'r')
call(593,94,'THE COST OF REUSE',
 'Duet read 4.16 MB across the batch, up from 1.83 MB for EagerReuse. DuetLocal matched the original read volume while cutting credits by 26.70%. With very few queries, preparing all answers in advance wasted work.',True)
text(44,718,'Synthetic CPU study    /    private crew handoff    /    real V72 on HOLD',10.2,'bold',sub)
end('Codex Desktop for Cloud Seeder    /    Lantern cross-page studies    /    tables/prefix.csv')

start(2,'Numerical argument','Keep the denominator intact',
 'Every stream has 2,048 rows. Each holds a scalar key and four signed values in ticks from -128 to 128. The query magnitude is an integer from 1 to 16.')
title(174,'1    Combine equal keys before any approximation')
par(44,201,524,'Let c(k) count the rows at key k and V(k) sum their four signed values. A zero sum removes a numerator contribution. Its count must still contribute to the total weight.',11.5,16,end=241)
rect(44,251,524,69,wash)
text(61,278,'w(k) = exp(qk / 512)          D = sum c(k) w(k)',12.2,'mono',ink)
text(61,303,'N = sum V(k) w(k)            y = N / (128 D)',12.2,'mono',ink)
title(361,'2    Reuse weights without merging unequal keys')
par(44,389,524,'For opposite keys, let p and n be the coefficients in one lane. Let u and v be the fixed-point weights. Positive and negative queries need pu + nv and pv + nu. Their sum and difference admit two exact integer products.',11.5,16,end=436)
rect(44,452,524,48,fog)
text(61,482,'sum = (p + n)(u + v)     difference = (p - n)(u - v)',11.1,'mono',ink)
par(44,529,524,'Parity uses this identity and halves the final combinations exactly. Duet keeps the direct products and only shares the loads and any high-precision prefix. Each sign retains its own rounding and decision.',11.5,16,end=571)
call(597,107,'3    CHECK THE RETURNED BF16 VECTOR',
 'Require 100 times the squared distance to the target to be at most the squared target norm. Equality passes. The nearest vector minimizes distance coordinate by coordinate, so a strict failure there proves impossibility. A refusal sends no words.')
end('EVIDENCE.md    /    duet_audit/README.md    /    source/Demand-argument.md')

start(3,'Evidence','One rounded vector, two verdicts',
 'At query +1, moving 1,600 row counts leaves the signed numerator and the nearest BF16 vector unchanged. Changing the denominator reverses the 10% decision.')
tab(163,[112,205,111,96],['Original','Nearest BF16 words','Verdict','Delivered'],[
 ['duet08','0000  0000  0000  8001','Feasible','4 words'],
 ['duet09','0000  0000  0000  8001','Impossible','None']],mark=(0,),alert=(1,),first=2,rh=32)
par(44,284,524,'The last word is the negative BF16 value closest to zero. A comparison of output words alone would miss the change. The independent reader evaluates the error against the physical input in each case.',11.4,16,end=326)
title(362,'Exhaustive over addresses on the tested streams')
tab(382,[209,84,82,88,61],['Source','Calls','Accurate','Impossible','Open'],[
 ['Previous signed addresses','18,784','17,423','1,361','0'],
 ['Additional addresses','36,480','36,448','32','0'],
 ['New challenge','1,536','1,444','92','0'],
 ['Descriptive union','56,800','55,315','1,485','0']],mark=(3,),rh=26)
par(44,542,524,'The 48 new streams are distinct from the 1,727 earlier ones. Only the new panel tests the locked designs on previously unseen inputs. Paired cases and query signs are correlated.',11.3,16,end=586)
call(608,99,'TWO READERS ON THE NEW PANEL',
 'A 1,152-bit weight reference and a separately written, shifted Taylor calculation agreed on all 1,536 verdicts, nearest vectors and tie masks. All five candidates matched every byte of the parent packet on all 1,775 streams.')
end('records/dscore/ledger.csv    /    tables/headline.json    /    controls/dtruth.json')

start(4,'Reuse','When preparation pays off',
 'For each stream, take the first H requests in the supplied order. Each point includes all 48 preparations, one shared startup and the requested work. No method sees future demand.')
tag(44,167,'NUMERICAL CREDITS    /    MILLIONS')
series=[('EagerReuse',mut),('Sieve',rust),('StrandGrid',blue),('Duet',main),('Choose','#835599')]
for i,(name,col) in enumerate(series):
    key([44,160,246,364,446][i],193,name,col)
axes(79,217,475,194,[1,2,3,4,5])
for m,col in series:
    xyline([a(m,j)/1e6 for j in range(1,33)],79,217,475,194,1,5,col,(1,16,32))
text(316,450,'Requests per stream',10,'bold',sub,'c')
title(490,'Lowest modeled bill among the signed readers')
for i,(u,v,m) in enumerate([(1,1,'Grid'),(2,10,'Fold'),(11,25,'StrandGrid'),(26,32,'Choose')]):
    lo=44+i*132
    rect(lo,508,128,65,wash if i%2==0 else fog)
    text(lo+12,530,'H = '+(str(u) if u==v else str(u)+' to '+str(v)),10,'reg',mut)
    text(lo+12,556,m,13,'bold',main if i%2==0 else ink)
call(601,104,'FASTEST READERS IN THE TIMING TEST',
 'Sieve had the lowest median Python process time from H = 1 to 22. Duet led from 23 to 32. These crossings describe one ordered challenge. Do not turn them into fixed thresholds for a different workload without measuring it.',True)
end('tables/prefix.csv    /    tables/timings.csv    /    logical credits include an explicit preparation bill')

start(5,'Tradeoffs','Measure arithmetic and reads together',
 'For the complete 48-stream batch, each precomputed method spends 112,985 credits on requests and reads 786,432 bytes online. Preparation explains their differences.')
methods=['EagerReuse','Sieve','Strand','StrandGrid','Solo','Duet','DuetLocal','Parity','Choose']
tab(160,[115,95,104,121,89],['Method','Seal credits','All credits','All bytes read','CPU ms'],[
 [m,f"{a(m,32,'seal'):,}",f"{a(m,32):,}",f"{a(m,32,'reads'):,}",f"{ms(m,32):.2f}"]for m in methods],mark=(5,6),rh=25.8)
par(44,450,524,'All reads include original input, public constants loaded during preparation and requests, and summary reads. Writes, cache traffic and image construction are outside this count. CPU times exclude the public startup.',11.3,15.6,end=496)
title(533,'Planning can cost more than it saves')
par(44,560,524,'Choose tries the direct and parity schedules. Its inner products saved 162,768 credits against Duet. After charging both plans, the saving fell to 86,064. Six streams switched from an apparent win to a loss.',11.4,16,end=601)
call(624,84,'MEASUREMENT CONDITIONS',
 'Fifteen serial rounds with warmup and rotated order on a shared Cloud CPU. Process medians describe CPython 3.12.14. Hardware throughput and energy remain open.')
end('controls/dtime.out    /    tables/seals.csv    /    public startup medians 0.946 ms grid and 0.025 ms step')

start(6,'Independent review','What a receiver should challenge',
 'A byte-identical packet proves agreement about the response. It can still belong to a different original. Verify the separately pinned input before interpreting a result.')
rect(44,165,524,111,dark)
for x,val,label in [(61,'1,775','distinct inputs'),(233,'1,533','distinct packets'),(402,'96','largest shared group')]:
    text(x,219,val,27,'sb',white)
    text(x,248,label,11,'bold',aqua)
title(315,'Two valid originals can share every response')
par(44,342,524,'If all rows have the same key, shifting that key by a constant multiplies the numerator and denominator by the same positive number. The answers agree. The receiver binds the raw digest, format, method and packet. Two positive controls passed and 25 mismatches or omissions were rejected.',11.3,15.7,end=402)
title(439,'One promising change still needs a fresh test')
par(44,465,524,'An extra zero precheck increased preparation on 1,685 of 1,775 streams. Reusing the existing zero tests instead saved 1,059,695 credits against Duet. The revised preparation did better on 908 streams and tied on 867. It still lost to EagerReuse on 128.',11.3,15.7,end=520)
call(546,105,'NEXT EXPERIMENT',
 'Freeze that zero shortcut before drawing new inputs. For two-dimensional keys, keep both coordinates and test grouping by the exact score after the query arrives. Retain large-support failures, strict exclusions and all setup costs.')
par(44,687,524,'Use README.md for the offline replay and HANDOFF.md for the audit order. All results concern the bounded synthetic test. General inference remains open.',11.1,15.5,sub,end=721)
end('delivery8/binding.py    /    controls/fused.json    /    tables/equivalent.csv    /    HANDOFF.md')
c.save()
