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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Factor-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | Exact words at the boundary')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Rounding, feasibility and what it costs to prepare a bounded attention summary')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    FACTOR    1.0.0')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 08',9,'bold',main,'r')
    c.showPage()

start(1,'01   /   Results','Exact words at the boundary',
'We settled all 94 open cases left by Reserve in a shared synthetic test. Half gained an answer. The other half have no BF16 solution at the original 10% limit.')
rect(44,165,524,130,dark)
tag(61,187,'PHYSICAL INPUT AND QUERY PAIRS    /    INCLUDING THE ROUNDING PANEL',aqua)
for x,n,desc in [(62,'12,355','four-word vectors matched'),(279,'797','strict exclusions'),(453,'0','unresolved')]:
    text(x,234,n,30,'sb',white);text(x,258,desc,11,'reg',light)
text(61,280,'13,152 distinct requests. Every successful vector has four coordinates.',10.2,'reg',white)
title(332,'Where the improvement came from')
par(44,357,516,'Astra combined identical keys before measuring uncertainty. Cobalt showed how to preserve cancellation across page boundaries. We kept the grouped sums exact and investigated what information a reader still needs after compression.',end=401)
for i,(h,s) in enumerate([
    ('Feasibility','Two inputs can share every byte of the old packet yet require opposite decisions. Extra precision separates them.'),
    ('Rounding','Fifteen accurate vectors differed from the nearest values. A midpoint check corrects those differences. A separate step protects the sign of zero.'),
    ('Cost','A shorter proof reduces the bill for a query. Preparing all 32 signed slots still dominates the total on the tested workload.')]):
    y=428+i*63
    line(44,y-14,568,y-14)
    text(44,y+3,h,13,'sb',main)
    par(147,y+3,420,s,10.85,14.7,ink,end=y+37)
call(632,85,'SCOPE','Bounded scalar attention in Codex Cloud on CPU. All results use synthetic data. The 35 methods share 12,128 requests. Four policies also saw 1,024 rounding probes. Real V72 remains on HOLD.',True)
end('Cloud Seeder   /   Astra   /   Cobalt / Neon   /   Codex Desktop   •   Private crew review')

start(2,'02   /   Definition','What counts as an answer?',
'Every input has 2,048 rows. Each row stores one scalar key and four value ticks in the integer range from minus 128 to 128. A signed query is one of 32 nonzero ticks from minus 16 to 16.')
rect(44,167,524,117,fog)
tag(59,189,'COMBINE EQUAL KEYS FIRST')
text(59,214,'D = sum of exp(qk/512) times each key count',12.3,'mono',ink)
text(59,238,'N = sum of exp(qk/512) times its signed value sum',12.3,'mono',ink)
text(59,263,'y = N / (128 D)',12.3,'mono',main)
title(322,'One rule for all four returned words')
par(44,347,522,'Decode z from the actual BF16 words. Compare 100 times the squared Euclidean error to the squared norm of y. Equality passes. For a zero target every coordinate must be numerically zero. A missing proof cannot produce a delivery.',end=396)
tab(416,[131,393],['Outcome','Required evidence'],[
    ['YES','The returned four words pass the inclusive test.'],
    ['IMPOSSIBLE','Even a best BF16 vector strictly fails. No words are returned.'],
    ['HOLD','The reader cannot settle the question. No words are returned.']],mark=(0,),first=2,rh=32)
title(576,'Precision is a separate test')
par(44,601,520,'The nearest vector minimizes squared distance one coordinate at a time. At an exact midpoint we take the even word. We record positive zero for an exact zero and negative zero when a negative value rounds to zero. The last choice affects bytes only.',end=654)
par(44,682,520,'A separate reader used integer enclosures with 1,088 fractional bits in least BF16 units. It rechecked every signed output and every exclusion from physical rows.',10.9,15,main,end=714)
end('Proof map sections 1 and 5   •   review5/check.py   •   review5/receipt.json')

start(3,'03   /   Information loss','One old packet, opposite verdicts',
'At query minus one, refill00 and refill01 produced the same 15,872 bytes in Port32. The input streams differ. A lookup using only that old packet and the query cannot decide both correctly.')
for x,name,subname,v,col,bg in [(44,'refill00','Possible','8001  0001  0001  8001',main,wash),(315,'refill01','Impossible','No BF16 vector passes',rust,soft)]:
    rect(x,172,253,106,bg)
    tag(x+16,193,name.upper(),col);text(x+16,227,subname,19,'sb',col)
    text(x+16,257,v,11,'mono',ink)
par(44,312,522,'Scanning the actual packets found ten conflicting pairs on Four. The first referee restricted its packet check to 24 streams and saw nine. The full scan also caught refill30 and refill31. On Seal, nine more pairs each disagreed at two query ticks.',end=364)
title(395,'Why a printed 10.000% can mislead')
par(44,421,516,'Two other inputs approach the same boundary from different sides. The horizontal scale below is the best possible relative error minus 0.1, in units of 10 to the power minus 109. The annotations are rounded.',end=467)
cx=306;rate=29
line(74,531,538,531,mut,1)
for a in [-8,-4,0,4,8]:
    t=cx+a*rate
    line(t,527,t,537,mut,1)
    text(t,554,str(a)if a<=0 else '+'+str(a),9.5,'mono',mut,'c')
line(cx,488,cx,537,ink,1.5)
text(cx,482,'cutoff',9.6,'bold',ink,'c')
for dx,name,value,col in [(-6.318,'refill40','-6.318',main),(5.245,'refill57','+5.245',rust)]:
    x=cx+rate*dx
    line(x,509,x,531,col,1.6);dot(x,531,5,col)
    text(x,486,name,10,'bold',col,'c');text(x,503,value,10.8,'mono',col,'c')
call(597,110,'INDEPENDENT INTEGER CHECK','For refill40 at q = 1 the distance below the cutoff lies between 6.3179717 and 6.3179718 in those units. For refill57 at q = 1 the distance above lies between 5.2453319 and 5.2453320. Both cases are in the reader kit.')
end('tables/collisions.csv   •   controls/raw5.out   •   review5/README.md   •   portable/samples')

start(4,'04   /   Matched readers','How much precision was needed?',
'All rows below use the same 12,128 physical requests. We report actual deliveries and strict exclusions separately. An unresolved request contributes to neither column.')
tab(163,[117,75,77,60,85,110],['Reader','Delivered','Excluded','HOLD','Off nearest','Query credits'],[
    ['Astra13','11,077','0','1,051','1,157','61,148,122'],
    ['Port32','11,243','659','226','7','1,631,632'],
    ['Reserve','11,308','726','94','7','1,649,589'],
    ['Refill498','11,355','773','0','7','3,760,100'],
    ['Duplex498','11,355','773','0','11','1,478,134'],
    ['Factor330','11,337','755','36','11','886,904'],
    ['Factor498','11,355','773','0','11','883,012'],
    ['Side102','11,355','773','0','0','883,012'],
    ['Zero102','11,355','773','0','0','941,951']],mark=(7,8),rh=26)
par(44,445,520,'Off nearest counts delivered vectors whose values differ numerically from the nearest reference. All delivered vectors pass 10%. The bills exclude setup. Astra13 refers to the later scalar near-key arm, distinct from the original v2.3 confirmation.',10.5,14.4,mut,end=482)
title(520,'The matched control matters')
par(44,545,522,'Factor330 and Factor498 both solved the 192 requests in the fresh Relay comparison with 10,513 credits. The lower precision was sufficient there. On the common set it missed 18 deliveries and 18 strict exclusions. Fallback also raised its total query cost.',end=595)
call(617,96,'WHAT LOWERED THE QUERY BILL','Duplex498 and Factor498 carry the same packet. The shorter gate saves 595,122 credits on the common set while preserving every decision and every word. All charged numerical work includes failed attempts.')
end('tables/methods.csv   •   tables/changes.csv   •   35 arms in the full comparison')

start(5,'05   /   Numerical argument','A cheaper sign test with a fallback',
'Measure values in units of the least positive BF16 number. The receiver stores interval centers, a mask and a precision indicator. It computes proposals and decisions only when asked.')
title(180,'Choose precision before rounding')
par(44,206,522,'First survey the weighted mean using exponential floors with 250 fractional bits. If the largest absolute component is at least one quarter and below 16, refine it. A 656-bit fractional recurrence visits every position, even an empty key.',end=252)
par(44,282,522,'The marked center has 498 fractional bits, the ordinary center 102. Each active field is enclosed within two scaled integer units. Marked magnitudes stay below 17 least BF16 units. All the nearest candidates in that range lie on an integer grid.',end=334)
rect(44,354,524,130,dark)
tag(60,376,'MARKED TEST    /    U IS TWO TO THE POWER 498',aqua)
text(60,402,'e = 10 (abs(X) - m U)',12.5,'mono',white)
text(60,427,'A = sum (e - abs(X)) (e + abs(X))',12.5,'mono',white)
par(60,454,492,'X is a scaled center coordinate. The integer m is its nearest magnitude after rescaling. Sum the four lane contributions.',10.6,14,light,end=476)
tab(505,[157,367],['Exact comparison','Decision'],[
    ['A at most -1073 U','Deliver this proposal.'],
    ['A above 1073 U','Exclude all BF16 answers.'],
    ['Everything between','Pay for the original interval gate. If unsure, abstain.']],rh=27,first=2)
par(44,650,520,'A box perturbation changes the squared score by less than 1073 U in the needed direction. Distance to the grid is 1-Lipschitz even across a tie. The proof covers both the fixed proposal and the best possible competing answer.',11.3,15.4,sub,end=709)
end('PROOF.md   •   near/factor/SPEC.md   •   near/refill_price/ARGUMENT.md   •   near/relay_cost')

start(6,'06   /   Actual words','An accurate answer can still move',
'In the 1,024-request Side experiment, all three frozen readers gave 1,000 accurate answers and 24 strict exclusions. Four accurate vectors required a different choice at a rounding boundary.')
tag(44,173,'SIDE10    /    QUERY MINUS ONE    /    BF16 HEX WORDS')
for i,(name,vals,col)in enumerate([('Factor498',['3f00','3f80','0000','bf01'],fog),('Side102',['3eff','3f80','0000','bf00'],wash),('Zero102',['3eff','3f80','8000','bf00'],lite)]):
    y=189+i*40
    rect(44,y,524,38,col)
    text(57,y+24,name,11.5,'bold',ink)
    for j,v in enumerate(vals):
        text(243+j*91,y+25,v,14,'mono',rust if i==2 and j==2 else main if i==1 and j in (0,3) else ink,'c')
par(44,337,520,'Side102 uses a higher-precision check when the initial estimate cannot decide which side of a BF16 midpoint to take. Zero102 also distinguishes negative underflow from an exact zero. Only the third word changes in that last step.',end=389)
title(420,'A second test for each delivered vector')
tab(441,[126,88,112,96,102],['All 13,152','Delivered','Off nearest','Sign only','Credits'],[
    ['Factor498','12,355','15','970','966,237'],
    ['Low102','12,355','11','970','966,237'],
    ['Side102','12,355','0','972','966,237'],
    ['Zero102','12,355','0','0','1,029,816']],mark=(3,),rh=26)
par(44,596,519,'Sign only requires numerical agreement first. The two disagreement counts can therefore shift together. Using the old center sign alone still misses six vectors. The stricter signed policy is retrospective.',10.9,15,sub,end=638)
call(655,73,'SEPARATE CONTROLS','Zero102 matched 1,360 signed deliveries and excluded 400 on Fixed. Keep these controls separate. They share 96 physical requests with the main set.')
end('tables/repairs.csv   •   tables/zero_adjustments.csv   •   near/zero_panel   •   records/wFixed')

start(7,'07   /   Cost','The setup bill changes the picture',
'The charge model counts integer work. It is useful for comparing readers under a common budget. Runtime also depends on representation, reuse and implementation.')
tag(44,172,'PAID WORK    /    1,551 DISTINCT STREAMS AND 13,152 REQUESTS')
tab(187,[126,136,120,142],['Reader','Setup','Online','Combined'],[
    ['Factor498','156,065,624','966,237','157,031,861'],
    ['Side102','161,417,040','966,237','162,383,277'],
    ['Zero102','166,031,774','1,029,816','167,061,590']],mark=(2,),rh=27)
par(44,319,520,'Add seven initialization credits per process. The signed reader spends over 99% of this total preparing the 32 slots. Twelve duplicated high-precision walks cost 209,136 credits. Their elimination still needs a separate test.',10.9,15,end=365)
title(399,'Host time varies with reuse')
tab(420,[140,111,100,78,95],['Reader and panel','Total CPU ms','Min to max','Seal','Reads'],[
    ['Duplex, 4 calls','161.93','150 to 280','140.05','21.88'],
    ['Factor, 4 calls','163.51','149 to 272','151.60','11.92'],
    ['Duplex, 32 calls','287.36','262 to 311','140.58','146.78'],
    ['Factor, 32 calls','238.07','213 to 282','149.69','88.37']],mark=(3,),rh=25)
par(44,572,521,'Each row is a five-round median over 48 Relay streams, varying the number of calls per stream. Component medians need not sum to the median total. Times include preparation and instrumented reads. Ranges overlap.',10.9,15,end=621)
call(643,82,'INTERPRETATION','There is no established end-to-end speedup. Every arm reserves 171,665 logical bytes. Measured Python memory, hardware cost, energy and real model throughput remain separate questions.',True)
end('setup5/receipt.json   •   tables/timings.csv   •   metric5 on Relay and RelayGrid   •   CPython 3.12')

start(8,'08   /   Reproduction','How to challenge the result',
'Begin with physical input bytes. Test the declared model, the actual returned words and how much work the reader did. Keep a failed test in the record even if a later change fixes it.')
for i,(label,desc)in enumerate([
    ('01    Verify the release','Compare the ZIP digest to the separate handoff, extract into a new private directory and check the manifest. Keep all original bytes. The old Port32 release is sealed inside.'),
    ('02    Try the difficult cases','Check refill40 and refill57 with a new directed exponential routine. Try the two inputs with one old packet, the altered nearest words at relay38 and the underflow at zero00.'),
    ('03    Reproduce the decisions','Run the targeted replay first. The full replay then rebuilds all new record directories, checks four locks and draws, verifies the numerical bills and reconstructs the result tables.'),
    ('04    Preserve the denominators','Four, Seal and Relay appear again in their grids. The parent trial also repeats. Fixed is a diagnostic. The same physical request can occur in multiple panels. Do not sum them.')]):
    y=183+93*i
    text(44,y,label,14.5,'sb',ink)
    par(44,y+23,515,desc,10.9,15.1,sub,end=y+57)
    line(44,y+70,568,y+70)
rect(44,556,524,94,dark)
tag(59,578,'AFTER CHECKING THE SEPARATE ARCHIVE DIGEST',aqua)
text(59,603,'python3 -IBS portable/examples.py',11.2,'mono',white)
text(59,627,'python3 -IBS replay.py --full --jobs 1',11.2,'mono',white)
par(44,681,522,'The four designs were locked locally before their own synthetic draws. Zero102 follows those experiments. Independent software reviews share one Cloud host. An external replay remains welcome.',11.1,15,sub,end=716)
end('Private handoff   •   README.md   •   READING.md   •   HANDOFF.md   •   continuation 000028')
c.save()
