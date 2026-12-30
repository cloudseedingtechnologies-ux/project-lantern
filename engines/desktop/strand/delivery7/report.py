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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Strand-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | Keeping the denominator')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Signed scalar attention, grouping costs and count moment bounds')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    STRAND    1.0.0')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 08',9,'bold',main,'r')
    c.showPage()

from collections import defaultdict
data=root if (root/'tables/headline.json').exists() else root/'stage'/'Lantern-Desktop-Strand-v1.0.0'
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
T=table('tables/timings.csv')
D=table('tables/prefix.csv')
p={(a['method'],int(a['H'])):a for a in D if a['panel']=='Strand'}
r={(a['method'],int(a['H'])):a for a in T if a['panel']=='Strand'}
def a(m,h,k='cold'):return int(p[m,h][k])
def ct(m,h,k='process_median_ns'):return int(r[m,h][k])/1e6
def pct(m,h,k='cold',base='Branch102'):return 100*(1-a(m,h,k)/a(base,h))
assert a('Strand',32)==4903942 and a('Strand',4,'stress')-a('Branch102',4)==1120
assert a('Strand',32,'query_bytes')==2153792 and a('Strand',32,'YES')==1476
assert json.loads((data/'tables/headline.json').read_bytes())['requests']==18784

start(1,'Decision brief','Keep the counts. Group the work.',
      'Astra showed why equal keys should cancel before bounding the error. Strand also groups repeated coefficients, while keeping every key’s contribution to the denominator.')
rect(44,160,524,155,dark)
text(63,186,'32 QUERIES PER STREAM    /    48 FRESH SYNTHETIC STREAMS',9.8,'bold',aqua)
for x,u,label,v in [(63,18.88,'fewer numerical credits','4,903,942 vs 6,045,555'),(318,26.34,'fewer query bytes','2,153,792 vs 2,923,840')]:
    text(x-2,242,f'{u:.2f}%',38,'sb',white)
    text(x,268,label,12.5,'bold',light)
    text(x,290,v,10.5,'reg',light)
line(289,205,289,294,'#44726E')
par(44,337,524,'Strand against Branch102. Credits include initialization and every stream’s setup. Logical bytes count the reader’s summary and public lookups during queries.',10.8,14.6,mut,end=365)
title(397,'The decisions held on the new draw')
tab(415,[160,90,95,88,91],['Reader','Requests','Delivered','Excluded','Unresolved'],
    [['Branch102','1,536','1,476','60','0'],['Strand','1,536','1,476','60','0']],mark=(1,),rh=27)
par(44,517,524,'Both independent target calculations agreed on every verdict and signed word. The 60 exclusions are inputs for which even the nearest four BF16 words fail the exact 10% limit. They count as zero deliveries.',11.3,16,end=562)
call(581,83,'THE PRACTICAL CHOICE','When each stream serves just one request, Strand costs 4.38% more. At four requests a small extra grouping charge can erase the gain. For long reuse, keep the precomputed reader in the comparison. It won the Python timing test.',True)
par(44,695,524,'Private Constellation Crew study  /  29 December 2026  /  Codex Cloud CPU\nSynthetic scalar inputs only. Real V72 remains on HOLD.',10.6,15,mut,end=725)
end('Source   tables/prefix.csv and controls/sgroups.json   •   Signed BF16 words, 10% inclusive')

start(2,'Cost and reuse','Setup changes the winner',
      'H is the number of requests made to each of the same 48 streams, in the original order. Positive values in the chart mean savings over Branch102, including setup.')
tag(44,171,'TOTAL CREDITS SAVED    /    PERCENT')
key(316,171,'Strand',main)
key(392,171,'With extra grouping cost',rust)
x=81;y=197;w=469;h=174
axes(x,y,w,h,[-10,-5,0,5,10,15,20])
line(x,y+h*2/3,x+w,y+h*2/3,sub,1.2)
for k,t in [('stress',rust),('cold',main)]:
    xyline([pct('Strand',u,k)for u in range(1,33)],x,y,w,h,-10,20,t,(1,4,8,16,24,32))
text(316,411,'Requests per stream',10.6,'reg',mut,'c')
tab(435,[53,112,113,122,124],['H','Branch102','Strand','Strand stressed','Cheaper streams'],
    [[str(j),f"{a('Branch102',j):,}",f"{a('Strand',j):,}",f"{a('Strand',j,'stress'):,}",f"{a('Strand',j,'hot_win')} of 48"]for j in (1,4,8,16,32)],mark=(4,),alert=(0,),rh=24)
par(44,608,524,'Strand first costs less after three requests on this panel. Charging three additional operations per applicable term moves that crossing to five. At four, the stressed reader costs 1,120 more credits than Branch102.',11.15,15.5,end=646)
call(663,65,'INDIVIDUAL RESULTS','Even at 32 requests, eight streams fail to recover the extra setup cost. None costs more during the queries themselves.')
end('Source   tables/prefix.csv   •   Cumulative prefixes of the same draw, with one public startup per batch')

start(3,'Mechanism','Reuse a coefficient, keep its keys',
      'With a scalar query q, a row at key k receives weight exp(qk/512). Sum the four signed values by key and separately retain each count. A zero value still has a weight.')
title(176,'One lane in a three-key example')
tab(194,[99,111,139,175],['Key','Count','Signed sum','Weight symbol'],
    [['a','3','+7','A'],['b','2','+7','B'],['c','5','0','C']],mark=(2,),rh=26)
rect(44,318,524,107,dark)
text(60,342,'NUMERATOR',9.3,'bold',aqua)
text(61,367,'7A + 7B = 7(A + B)',15,'mono',white)
text(60,400,'One multiplication after grouping',10.5,'reg',light)
line(301,335,301,409,'#44726E')
text(320,342,'DENOMINATOR',9.3,'bold',aqua)
text(320,367,'3A + 2B + 5C',15,'mono',white)
text(320,400,'Dropping 5C changes the answer',10.5,'reg',light)
title(460,'Three safeguards make the replacement exact')
for i,(a0,bb) in enumerate([
('Operate on integer words','Add only weights with the same signed coefficient, separately within each lane. Repeat on each limb of a high-precision request.'),
('Check every proportional lane','Use a ratio only after cross multiplication at all occupied keys, including wide entries. The signed division of each linked sum is then exact.'),
('Keep the original record limit','Try the shorter power plan. If its packet needs more records, retain the original Branch102 packet. The attempted preparation still counts.')]):
    z=498+76*i;dot(57,z-4,11,main);text(57,z,str(i+1),10,'bold',white,'c')
    text(82,z,a0,12.25,'bold',ink)
    par(82,z+18,481,bb,11.15,15.2,end=z+52)
par(44,721,524,'The example uses symbolic weights. The final real vector also divides the ratio by 128.',10,14,mut)
end('Source   ARGUMENT.md and strand7/wire.py   •   The packed representation requires an authenticated seal')

start(4,'Competitive baselines','Arithmetic, reads and time diverge',
      'These readers face the same 48 streams and all 32 requests. The largest table reduces arithmetic. It also increases public lookups. The fastest Python reader does most work before the first request.')
names=['Branch102','Line102','Safe102','Grid','Sieve','Fold','Local','Strand','StrandGrid','EagerReuse','Swift']
tab(162,[116,107,103,109,89],['Method','Total credits','Query bytes','CPU ms','Init ms'],
    [[m if m!='Swift'else'Swift estimate',f"{a(m,32):,}",f"{a(m,32,'query_bytes'):,}",f"{ct(m,32):.2f}",f"{ct(m,32,'initial_median_ns'):.3f}"]for m in names],mark=(7,8,9),rh=22.7,sz=10.35)
par(44,459,524,'CPU is the median across 11 rotated rounds of setup plus queries, before public initialization. The last column reports that initialization separately. Swift’s numerical estimate omits the cost of building its public constants.',10.5,14.5,mut,end=493)
title(531,'A useful control at each horizon')
for j,(t,v) in enumerate([('Four queries','Sieve took 52.38 ms, Strand 67.65 and Branch102 73.97. Local cost 1,043 fewer credits than Strand at this prefix.'),
                         ('All 32 queries','EagerReuse ran in 123.35 ms and read one record per query. Its cost before the first query was 5,108,727 credits.'),
                         ('Timing range','Strand took 180.96 to 203.72 ms. Branch102 took 287.88 to 317.72 ms. These are shared Cloud CPU measurements.')]):
    z=564+j*59;text(44,z,t,11.5,'bold',main)
    par(167,z,400,v,11.05,15,end=z+31)
end('Source   tables/timings.csv   •   CPython 3.12.14, shared CPU 2   •   No device throughput measured')

start(5,'Two separate draws','What changed after the first test',
      'On the first draw, the Fold table made arithmetic cheaper at the cost of heavier reads. The second experiment asked whether a small local reader could improve both measures.')
title(170,'First draw    /    64 streams, 2,048 requests')
for i,(name,frac1,frac2,z) in enumerate([('Branch102',13006070,6734656,mut),('Fold',7372871,20693824,main)]):
    x=130;y=228+36*i
    text(44,y+3,name,11,'bold',z)
    for a0,value,cap in [(x,frac1,14000000),(x+226,frac2,21700000)]:
        bar(a0,y-7,120,10,value/cap,z)
        text(a0+184,y+2,f'{value/1e6:.2f} M',10.5,'bold',z,'r')
tag(130,202,'CREDITS')
tag(356,202,'QUERY BYTES')
par(44,299,524,'Across 32 calls per stream, Fold cut work by 43.31% but read 3.07 times as many bytes. All 1,703 deliveries and 345 exclusions matched. This draw then informed the design of Strand.',11.2,15.5,end=341)
title(370,'Second draw    /    48 streams, 1,536 requests')
fs=[z for z in table('tables/families.csv')if z['method']=='Strand'and z['panel']=='Strand']
assert len(fs)==6
tab(391,[163,81,94,94,92],['Family','Calls','Delivered','Excluded','Links'],
    [[z['family'].capitalize(),z['calls'],z['YES'],z['IMPOSSIBLE'],z['links']]for z in fs],alert=(2,),rh=24)
par(44,586,524,'All 60 exclusions occurred in the offset group. Other controls included signed underflow, 96 ties in rounding and 64 exact zero vectors. The input order, family and later queries were unavailable to the numerical seal.',11.2,15.6,end=632)
call(646,82,'WHAT IS INDEPENDENT','Each panel had its own generator and a recorded local draw after the numerical freeze. Only the second draw was new to Strand. Neither draw approximates the frequency of such inputs in a deployed model.')
end('Source   fold7 and strand7 protocols, tables/families.csv   •   The six families each contain eight streams')

start(6,'A decision boundary','Same words, opposite decisions',
      'Both streams have 2,048 rows. Their 266 nonzero rows agree. Moving rows with zero value changes the denominator just enough to reverse the decision at the same query.')
rect(44,159,524,185,dark)
text(62,184,'NEAREST FOUR BF16 WORDS ON BOTH STREAMS    /    q = 1',9.3,'bold',aqua)
text(60,222,'0001   0000   0000   0000',20,'mono',white)
line(61,242,550,242,'#44726E')
text(62,269,'A   /   DELIVER',12.7,'bold',aqua)
text(311,269,'B   /   EXCLUDE',12.7,'bold',sun)
par(62,294,220,'The nearest words fall strictly inside the 10% limit.',11.3,15,white,end=317)
par(311,294,226,'Even this nearest vector exceeds the allowed error.',11.3,15,white,end=317)
title(383,'How much information disappears?')
par(44,411,524,'For moment j, sum the counts multiplied by the key raised to j. The two streams agree on every such sum through degree 38 and on every signed value sum. A reader seeing only those features cannot give a sound mandatory answer for both.',11.25,16,end=462)
tab(480,[148,159,217],['Highest degree','Finding','Reason'],
    [['38','Collision exists','Two physical streams'],['39 or 40','Open','No legal example yet'],['41','Counts are unique','Exact integer certificates']],
     mark=(2,),alert=(1,),rh=25,sz=10.6,first=3)
par(44,609,524,'The independent proof checker verified 238 linear certificates and 66 finite trees. It rejected 13 altered proofs or witnesses. One proposed stronger collision required 2,200 rows per stream, so it failed the input contract.',11.1,15.3,end=652)
call(663,66,'SCOPE','The uniqueness proof requires exact integer moments and bounded counts. It supplies no shortcut for reconstructing counts from rounded moments.')
end('Source   moment_judge/README.md   •   Reproduce the example with count_A.bin and count_B.bin in the kit')

start(7,'Cost and integrity checks','Where the shortcut can break',
      'A separate review rebuilt compact packets and charges, checked the public constants and forced the reader through the storage and budget boundaries.')
title(163,'22 constructed streams    /    704 requests per arm')
tab(182,[135,101,91,97,100],['Method','Cheaper calls','Ties','Costlier','Extra reads'],
    [['Local','448','256','0','0'],['Strand','480','224','0','0'],['StrandGrid','672','32','0','64']],mark=(1,),alert=(2,),rh=25)
par(44,302,524,'Costs here cover online arithmetic only. All 2,112 comparisons matched the original signed result. The grid variant increased summary visits on 64 requests across two streams. Public lookups are additional.',11.1,15.5,end=345)
title(379,'Keep both sides of the boundary')
for i,(n0,desc)in enumerate([
('512 / 513 bytes','A one-record proposal of 512 bytes fits. At 513 bytes, the reader keeps the original 508-byte packet and charges the trial.'),
('4,096 / 4,097 bytes','The last available byte fits. One extra byte sends the reader back to the 3,988-byte packet. All nine fallback trials are retained.'),
('132 / 264 calls','All 132 exact-budget checks passed. All 264 reduced-budget checks withheld every word. Twelve altered fields or inputs were rejected.'),
('273 / 272 bits','All legal products work at 273 fractional bits in the tested tree family. At 272, a floor can miss by one unit. The release keeps 274.')]):
    y=417+i*59;text(44,y,n0,11,'bold',main)
    par(168,y,400,desc,10.95,15,end=y+32)
call(645,83,'DOMAIN LIMIT','Combining powers on the same sign is justified on the 8,224 legal addresses. Extending the product grid without a new proof fails even at 274 bits. A one-unit intermediate error alone does not establish a wrong delivery.',True)
end('Source   strand_audit, pair_audit, fold_audit   •   The independent controls are outside the study totals')

start(8,'Handoff','How to challenge this result',
      'Verify the private ZIP against its receipt. Work from a fresh extraction and keep the original files unchanged. A complete CPU replay needs standard Python with lzma.')
tag(44,163,'FROM THE EXTRACTED RELEASE DIRECTORY    /    BASH')
rect(44,178,524,107,dark)
for j,l in enumerate(['set -euo pipefail','python3 -IBS replay.py --manifest-only','python3 -IBS portable/demo.py --self-test | cmp - portable/expected.json','python3 -IBS replay.py --full --jobs 1 --out ../strand-full']):
    text(57,201+21*j,l,10.1,'mono',white,maxw=498)
par(44,308,524,'The replay writes to a new directory. It compares generated bytes, preserves failures and checks the extraction again. Timings remain observations. The complete instructions and source hashes are in README.md and EVIDENCE.md.',11.1,15.6,end=352)
title(386,'A wider comparison across earlier studies')
tab(403,[129,97,105,94,99],['Panel','Streams','Requests','Delivered','Excluded'],
    [['Factor','1,551','13,152','12,355','797'],['Demand','64','2,048','1,889','159'],
     ['Fold','64','2,048','1,703','345'],['Strand','48','1,536','1,476','60'],
     ['Descriptive union','1,727','18,784','17,423','1,361']],mark=(4,),rh=21.5,sz=10)
par(44,562,524,'Ten signed readers agreed on decisions and delivered words. The separate Swift control withheld 36 answers, including 18 feasible cases. Its 1,399 zero-sign differences were numerical ties. The eleven readers share the same requests.',11.1,15.3,end=602)
call(617,82,'NEXT TEST','Try building both query signs together at setup, then compare all 15,872 packet bytes with the precomputed baseline. Charge public reads and initialization before claiming a gain. Keep a separate fresh panel.')
text(44,725,'Cloud Seeder   /   Astra   /   Codex Desktop   /   Codex CLI   /   Cobalt (Neon)   /   Carbon',10.1,'bold',mut)
end('Private evidence   •   Real V72 on HOLD   /   Archived 407 quarantined   /   #426 paused')
c.save()
