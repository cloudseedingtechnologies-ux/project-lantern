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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Horizon-v1.3.1.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | When the answer can stay the same')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    HORIZON    1.3.1')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 08',9,'bold',main,'r')
    c.showPage()

num=1
c.bookmarkPage('p1');c.addOutlineEntry('Verdict','p1')
rect(0,0,612,255,dark)
text(44,38,'CONSTELLATION CREW     /     LANTERN DESKTOP',10,'bold',aqua)
text(568,38,'HORIZON   1.3.1',10,'bold',white,'r')
line(44,52,568,52,'#41636C')
text(44,109,'The same words,',39,'sb',white)
text(44,156,'a different verdict',39,'sb',white)
par(45,194,407,'An independent test of four-lane BF16 attention on a bounded two-dimensional key grid.',13,18,light)
# The two points of one real decision flip straddle a shared rule.
for k in range(4):
    for j in range(4):
        dot(479+24*k,96+24*j,2.3,'#50777A')
line(466,131,566,131,light)
line(495,110,542,152,aqua,1.8)
dot(495,110,6,aqua);dot(542,152,6,sun)
text(44,285,'BREAKWATER     /     24 FRESH SYNTHETIC STREAMS     /     384 REQUESTS',10,'bold',main)
for x,n,l,co in [(44,289,'Accurate answers',main),(221,35,'Proved impossible',ink),(399,60,'Withheld',rust)]:
    text(x,335,str(n),34,'sb',co);text(x,357,l,12,'bold',sub)
xx=44
for n,col in [(289,main),(35,ink),(60,rust)]:
    ww=n*524/384
    rect(xx,375,ww,12,col);xx+=ww
title(428,'Harbor fell short of the coverage target')
par(44,457,521,'The primary reader proved signed nearestness for 224 of 289 deliveries. All 289 met the inclusive 10% accuracy rule. The two independent numerical checks found no false delivery or exclusion. A refusal has no answer to score.',12,17,end=514)
par(44,533,521,'The new correction recovered six zero signs on an earlier panel. It added no new proofs over Tide on this draw. Every withheld request came from one family. A much more expensive dense reader decided them all.',12,17,end=589)
call(615,94,'RECOMMENDATION    /    PAUSE FOR CREW REVIEW','Keep the exact accuracy test and signed-nearest proof as separate outputs. Preserve Shoal as a refusal test and Shelf as a rounding test. Keep real V72 on hold.',True)
end('Private handoff   /   Codex Cloud CPU   /   29 December 2026   /   Tables in board and tab15')
start(2,'01   /   Test design','What each verdict means','Each wire contains 2,048 physical rows with two key ticks and four value ticks per row. The reader sees the batch length before setup. The query addresses arrive later.')
rect(44,174,524,105,fog)
tag(59,196,'THE CONTRACT    /    ALL FOUR RETURNED WORDS')
text(59,222,'w = exp((ax + by)/512)',12,'mono',ink)
text(59,242,'target = sum(w v) / (128 sum(w))',12,'mono',ink)
text(59,262,'100 ||output - target||² <= ||target||²',12,'mono',ink)
title(315,'Two checks on the same answer')
par(44,342,521,'The accuracy test uses the Euclidean norm. Equality passes. If the exact target is zero, the output must also be zero. To prove impossibility, bound the error of the closest representable vector and show it exceeds the limit strictly.',11.8,16.5,end=398)
par(44,418,521,'Signed nearestness is a tighter requirement. It includes nearest-even ties, negative underflow and positive zero for an exact zero. A delivered vector can pass the accuracy test while one or more words differ from the nearest vector.',11.8,16.5,end=477)
title(508,'What the independent checks saw')
tab(527,[322,202],['Physical check','Breakwater'],[
 ('Possible / impossible','313 / 71'),('Raw signed words checked by Q2048','1,536'),('Comparisons across ten method records','3,840'),
 ('Negative underflows / exact ties','110 / 0'),('Exact budget, one short and zero','All 384 primary calls')],rh=24,mark=(0,))
par(44,698,521,'The generator, readers and tariffs were committed locally before the draw. There is no external timestamp or independent hardware replication.',10.8,15,end=721)
end('Sources   /   harbor15/PROTOCOL.md    •    controls/balign.out    •    tables/board/receipt.json')
start(3,'02   /   Fresh challenge','Where the coverage breaks','All 60 primary refusals used the medium precision schedule on Shoal. The rounding problem is different. Shelf and Soundings accounted for all 65 unproved deliveries.')
tab(166,[117,67,84,80,76,100],['Family','Calls','Accurate','Strict','HOLD','Proved'],[
 ('Channel',96,61,35,0,61),('Narrows',64,64,0,0,64),('Shoal',64,4,0,60,4),('Shelf',64,64,0,0,5),('Soundings',96,96,0,0,90),('Total',384,289,35,60,224)],rh=26,alert=(2,),mark=(5,))
title(383,'What is inside the two gaps?')
tag(44,416,'60 WITHHELD REQUESTS')
rect(44,430,210,16,main);rect(254,430,314,16,rust)
text(44,467,'24 feasible answers',11,'bold',main)
text(568,467,'36 impossible cases',11,'bold',rust,'r')
tag(44,507,'65 ACCURATE DELIVERIES WITHOUT A SIGNED PROOF')
rect(44,521,492,16,blue);rect(536,521,32,16,sun)
text(44,559,'61 numerical differences',11,'bold',blue)
text(568,559,'4 exact matches',11,'bold',ink,'r')
par(44,591,524,'The uncertainty masks covered all differing coordinates. Here the discrepancies changed numerical words. None was confined to a zero sign.',11.4,16,end=631)
call(649,73,'BANK COMPARISON','Harbor64 recovered three feasible Shoal requests and two more signed proofs on Shelf. No delivery or proof was lost. It still withheld 57 requests.')
end('Sources   /   controls/panel15.csv    •    tables/board/families.csv    •    tables/board/remaining.csv')
start(4,'03   /   Exact margins','A one-tick change flips the answer','In two pairs of physical streams, 1,024 rows move by one negative y tick. The other 1,024 stay fixed. All value fields stay fixed. Three queries change feasibility while keeping the same four signed nearest words.')
tag(44,181,'NEAREST RELATIVE ERROR MINUS 10%    /    UNITS OF 10^-154')
mid=306;scale=97
for a in (-2,-1,0,1,2):
    x=mid+a*scale
    line(x,210,x,374,ink if a==0 else edge,1.2 if a==0 else .6)
    text(x,202,str(a),9,'mono',sub,'c')
for j,(q,lo,hi,i,k) in enumerate([('(4,-1)',-2.075169,.419469,'16','04'),('(-4,-1)',-.161016,2.284205,'04','16'),('(2,-1)',-1.984145,.228454,'00','14')]):
    y=239+j*56
    m=mid+lo*scale;n=mid+hi*scale
    line(m,y,n,y,'#84A3A2',2)
    dot(m,y,5,main);dot(n,y,5,rust)
    text(m,y-11,'break'+i,9.5,'bold',main,'c')
    text(n,y-11,'break'+k,9.5,'bold',rust,'c')
    text(mid,y+17,q,9,'mono',mut,'c')
tag(44,404,'FEASIBLE',main)
text(568,404,'IMPOSSIBLE',9.3,'bold',rust,'r')
tab(422,[95,198,117,114],['Query','Same nearest words','Lower side','Upper side'],[
 ('(4,-1)','0004 0004 0001 8000','-2.07517','+0.41947'),('(-4,-1)','0004 0004 0000 0000','-0.16102','+2.28420'),('(2,-1)','8004 8004 0000 8000','-1.98415','+0.22845')],first=2,rh=25)
par(44,552,524,'The plotted values are rounded for display. Independent Taylor bounds give integer endpoints in units of 10^-210. Each interval lies strictly on one side of zero. All six primary decisions agree with the physical references.',11.3,16,end=606)
call(633,83,'WHY THE WORDS ALONE ARE INSUFFICIENT','The target moved inside one rounding cell. Its relative distance to the same output can cross 10%. A receiver must bind the verdict to the original rows and query.')
end('Sources   /   harbor15/pairs.py    •    controls/pairs15.out    •    controls/panel15.csv')
start(5,'04   /   Reader comparison','Equal totals hide different proofs','Breakwater used one bank per reader, all setup costs and a public start per wire. The dense baseline pays more up front and much less on each query.')
tab(170,[127,75,66,62,73,121],['Reader','Accurate','Strict','HOLD','Proved','Total credits'],[
 ('Shore',289,35,60,224,'9,624,365'),('Tide',289,35,60,224,'10,369,137'),('Harbor',289,35,60,224,'10,369,137'),
 ('Ripple',292,35,57,229,'9,646,651'),('Harbor64',292,35,57,229,'10,891,996'),('Dense Horner',313,71,0,224,'94,885,184')],rh=27,mark=(2,5))
title(396,'Harbor and Horner each proved 224 answers')
rect(44,422,58,28,blue);rect(102,422,408,28,main);rect(510,422,58,28,rust)
for x,v in [(73,'28'),(306,'196 shared'),(539,'28')]:text(x,441,v,11,'bold',white,'c')
text(44,470,'Harbor only',10.5,'bold',blue)
text(568,470,'Horner only',10.5,'bold',rust,'r')
par(44,505,524,'Horner gained 24 proofs on Shoal and four on Shelf. It lost 23 on Narrows and five on Shelf. The two readers returned different words on 84 common deliveries. A combined total would assume an unpriced way to choose between them.',11.5,16,end=563)
par(44,589,524,'Changing the bank helped more than adding sign work on this draw. Ripple cost 22,286 more credits than Shore, read 7,170,936 fewer logical bytes and proved five more answers. Harbor added 744,772 credits to Shore with no gain.',11.5,16,end=648)
call(663,60,'PRACTICAL CONTROL','Keep plain Ripple and dense Horner in the next equal-budget comparison.')
end('Sources   /   tables/tab15/results.csv    •    tables/board/totals.csv    •    controls/panel15.csv')
start(6,'05   /   The earlier repair','What the sign correction can do','Very small coordinates can round to either sign of zero. A proof must recover the sign from the original data. The accuracy rule can still pass if another lane carries the norm.')
title(183,'Follow-up on the Valley panel')
tab(202,[123,75,78,88,160],['Reader','Accurate','Proved','Sign only','Total credits'],[
 ('Shore',240,207,29,'7,673,946'),('Tide',240,237,3,'8,360,582'),('Harbor',240,240,0,'8,399,123'),('Tide64',240,240,0,'8,775,249')],rh=25,mark=(2,))
par(44,356,524,'All four also excluded 40 cases. Tide missed six zero signs on three vectors. Harbor selected nearby rounding contacts for other lanes of a direction already under examination. The development repair cost 38,541 additional credits.',11.5,16,end=419)
title(451,'What happens if the trigger disappears?')
par(44,479,524,'We changed two auxiliary lanes on 18 development wires and kept the hard coordinates. The cue that starts the search disappeared. Both banks delivered 36 accurate answers over two addresses per wire.',11.5,16,end=529)
tab(550,[138,126,126,134],['Method','Proved / 36','Query credits','Read bytes'],[
 ('Harbor','18 / 36','513,892','1,274,472'),('Harbor64','36 / 36','803,322','580,464')],alert=(0,),rh=23)
call(644,80,'BOUNDARY OF THE REPAIR','A better contact on a detected direction cannot repair a direction that was never proposed. Breakwater produced 3,984 stripe-side checks and no radial terms.',True)
end('Sources   /   ARGUMENT.md    •    controls/hide.out    •    controls/newcert.out    •    tables/board')
start(7,'06   /   Compute and timing','Setup changes the timing result','The separate reader speed test used 24 streams with 64 requests each. Five rounds rotated the methods on one Cloud CPU with initialized banks. No query answers were cached.')
tag(44,171,'MEDIAN PROCESS CPU TIME    /    SECONDS FOR THE MAIN PANEL')
for j,(method,t) in enumerate([('Sprint.Shore',1.902585487),('Sprint.Ripple',2.004614847),('MirrorLive',2.273993581),('Turbo.Shore',2.748509283),('Turbo.Ripple',3.134478535)]):
    y=196+30*j
    text(44,y+10,method,10.6,'bold',ink)
    bar(148,y,354,12,t/3.2,main if j<2 else rust if j==2 else blue)
    text(568,y+10,f'{t:.3f}',11,'mono',ink,'r')
title(380,'Where the time went')
tab(399,[173,117,112,122],['Method','Setup seconds','Query seconds','Stream wins'],[
 ('Sprint.Shore','0.757','1.145','18 / 24'),('Sprint.Ripple','0.798','1.207','17 / 24'),('MirrorLive','2.119','0.164','Reference')],rh=23,mark=(0,))
par(44,522,524,'The ratio of total medians puts Sprint.Shore 16.3% below MirrorLive. It won all five full rounds but lost on streams far18 through far23. Setup and query medians are computed separately. MirrorLive was much faster after setup.',11.5,16,end=592)
par(44,614,524,'The price model gives Shore 24.19 million main-panel credits against 48.27 million for MirrorLive. On the older history, Shore used fewer credits but read more logical bytes. Arc was slightly cheaper on that history.',11.5,16,end=671)
tag(44,711,'NO HARBOR TIMING CLAIM    /    NO GPU OR MODEL MEASUREMENT',rust)
end('Sources   /   controls/bench15.out    •    controls/clock15.out    •    meter_speed/deliver')
start(8,'07   /   Handoff','Keep the failures in the record','The full package contains 399 distinct wires and 67,181 addresses in 15 shards. These include historical inputs, controls and development comparisons. Only Breakwater was fresh for Harbor.')
title(177,'Six successive source commitments')
tab(197,[105,130,289],['Round','Panel','What to retain'],[
 ('Horizon','Main and Angles','Reserve underestimation exposed later'),
 ('Meridian','Radial and Reserve','Rounding differences despite accurate deliveries'),
 ('Arc','Fog and Arcs','Ten holds on Arcs'),
 ('Shore','Summit','190 signed proofs in 214 deliveries'),
 ('Tide','Valley','Six reversed signs in three deliveries'),
 ('Harbor','Breakwater','60 holds and 65 unproved deliveries')],rh=25,sz=10.2,first=3,alert=(5,))
par(44,403,524,'The original reserve check failed on 212 diagnostic calls. The chosen route would encounter 164. Corrected accounting yielded 55 deliveries, four exclusions and 105 refusals on those 164. The archive retains the original errors and corrected records.',11.3,16,end=469)
title(502,'Start a private replay')
par(44,529,524,'Check the ZIP digest against the independent handoff pin before extraction. Review the code, use a fresh directory, then run these commands from the extracted root with CPython 3.12 or 3.13 on Debian 13.',11.3,16,end=581)
rect(44,596,524,68,fog)
text(58,620,'python3 -IBS replay.py --manifest-only',10.4,'mono',ink)
text(58,644,'python3 -IBS replay.py --panel breakwater --out ../review',10.4,'mono',ink)
par(44,694,524,'For the whole study, follow README.md. Preserve the older receipts. V72 stays on hold, archived 407 is quarantined and #426 stays paused.',11.3,16,end=724)
end('Cloud Seeder    /    Astra    /    Codex Desktop    /    Codex CLI    /    Cobalt (Neon)    /    Carbon')
c.save()
