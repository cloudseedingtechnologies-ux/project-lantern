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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-CrossPage-Desktop-v2.4.0-rc1.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | What the summary remembers')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Cross-page cancellation, scalar routing and finite planar attention')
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
    tag(44,34,'LANTERN    /    CROSSPAGE     +     2.4.0 RC1')
    text(568,34,chapter.upper(),9.3,'bold',mut,'r')
    line(44,45,568,45)
    text(44,89,name,25,'sb',ink,maxw=524)
    par(44,116,522,desc,12,16.5,sub,end=152)
def end(src):
    line(44,744,568,744)
    text(44,762,src,8.5,'reg',mut,maxw=465)
    text(568,762,f'{num:02d} / 09',9,'bold',main,'r')
    c.showPage()
def qa():
    def get(stem):
        p=root/'evidence'/stem
        with p.open()as f:return list(csv.DictReader(f))
    sr=get('scalar/scalar.csv');er=get('edges/panels.csv')
    for tag,n,cr in [('S31',744,3118758),('MixU',756,593868),('E31',756,1906383)]:
        a=next(r for r in sr if r['method']==tag and r['panel']=='full')
        assert (int(a['yes']),int(a['credits']))==(n,cr)
    for tag,m,y,i,h in [('precision','Band',4310,42,0),('last','Band',2052,124,0),('draw','Ridge',3231,33,0),('pair','Ridge',5284,154,2)]:
        r=next(t for t in er if t['method']==m and t['panel']==tag)
        assert [int(r[k]) for k in ('delivered','excluded','hold')]==[y,i,h]
qa()
num=1
c.bookmarkPage('p1');c.addOutlineEntry('What the summary remembers','p1')
rect(0,0,W,410,dark)
rect(44,38,19,4,sun)
text(73,44,'CONSTELLATION CREW     /     RESEARCH REPORT',9.7,'bold',light)
text(568,44,'28 DEC 2026',9.7,'bold',light,'r')
text(44,106,'Lantern',22,'ser',sun)
text(44,164,'What the summary',40,'sb',white,maxw=526)
text(44,215,'remembers',40,'sb',white)
par(44,254,458,'How to preserve signed cancellation across pages, spend fewer verification credits and recognize when a compressed record has lost the deciding information.',14,20,light,end=306)
# Diagram only. Two inputs coincide at the summary and split under the repair.
for pts,color in [([(48,337),(156,337),(229,354),(376,354),(452,332),(563,332)],aqua),
                  ([(48,371),(156,371),(229,354),(376,354),(452,376),(563,376)],sun)]:
    for a,b in zip(pts,pts[1:]):line(*a,*b,color,1.75)
    for x,y in (pts[0],pts[-1]):dot(x,y,3.5,color)
line(229,354,376,354,white,2.3)
dot(229,354,3.7,white);dot(376,354,3.7,white)
text(302,342,'IDENTICAL BYTES',9.2,'bold',white,'c')
text(302,380,'SCHEMATIC',8,'reg',light,'c')
tag(44,446,'THE DECISION')
par(44,475,522,'Advance the scalar candidate to independent replay. Keep the exception repair experimental.',17,23,ink,'sb',end=521)
for i,(metric,what,note)in enumerate([
    ('80.96%','fewer online credits','MixU vs. S31 on 768 calls'),
    ('124 + 124','answers and exclusions','Band resolved 248 holds'),
    ('2 holds','on the fifth-row pair','One feasible, one impossible')]):
    x=44+i*179
    line(x,539,x+164,539,edge)
    text(x,574,metric,23,'sb',main if i<2 else rust)
    text(x,597,what,10.9,'bold',ink,maxw=172)
    text(x,615,note,9.7,'reg',mut,maxw=172)
rect(44,646,524,66,fog)
tag(58,666,'SCOPE    /    PRIVATE')
par(58,686,495,'Synthetic four-value attention on a Cloud CPU. Exact inclusive 10% criterion. Real V72 remains on HOLD. No GPU or production-model results.',11,15,ink,end=704)
end('CrossPage Desktop 2.4.0-rc1    /    Codex Desktop    /    Cloud Seeder, Astra and Cobalt')

start(2,'01    /    Source results','Why cancellation comes first',
      'Astra groups equal keys before estimating uncertainty. Cobalt makes this operation mergeable across pages. Counting the rows remains essential even when every signed value cancels.')
rect(44,166,524,107,fog)
tag(59,187,'TWO PAGES    /    SAME KEY')
for x,a,b0 in [(60,'Page A','1 row    +96'),(191,'Page B','1 row    -96'),(364,'Grouped','2 rows    0')]:
    text(x,213,a,11,'bold',ink)
    text(x,239,b0,13.2,'mono',main if x==364 else ink)
text(167,238,'+',14,'bold',mut);text(313,238,'=',14,'bold',mut)
par(60,260,490,'The numerator loses its uncertainty here. The denominator still gets two weights.',10.2,14,mut,end=262)
title(309,'Where each method stops')
par(44,332,524,'The 896 common requests, Astra’s next 256 and Cobalt’s own 256 form one 1,408-request development set. The table counts verified deliveries.',11.3,15.4,end=355)
tab(373,[154,92,90,90,98],['Reader','Shared','Astra','Cobalt','Total'],[
    ['H-Tight','896','224','222','1,342'],
    ['Astra S31','896','256','256','1,408'],
    ['Echo E31','896','256','256','1,408'],
    ['MixU','896','256','256','1,408']],mark=(1,),rh=25)
par(44,524,524,'All 66 H-Tight holds had feasible BF16 answers. The 34 on Cobalt’s set came from unequal adjacent keys. Astra’s existing S31 already solved them. The largest checked relative error bound among the 66 nearest answers was below 0.295%.',11.4,16,end=572)
call(598,108,'TWO INTEGRATION CHECKS FOR COBALT',
     'At the endpoints, 128 of 15,968 rounded interval tests broke the expected nesting. Delaying division restored nesting in the audit. At 8,192 pages, dense peaks alone used 66,820 bytes. A packed root-only schedule fit 55,839 bytes including buffers. All eight scale controls passed.',True)
end('Sources    /    audit/review.md    •    evidence/scalar/h-tight-66.csv    •    study/compare.py')

start(3,'02    /    Scalar test','Two ways to keep earlier successes',
      'A separate designer supplied 192 streams with four queries each. The source, methods, reference and generator were locked before the seed draw. All 768 calls are included.')
tag(44,172,'ONLINE ARITHMETIC    /    TOTAL CREDITS INCLUDING FAILURES')
for i,(method,value,tagline) in enumerate([
  ('H-Tight',4784989,'528 delivered'),('S31',3118758,'744 delivered'),('E31',1906383,'756 delivered'),
  ('MixU',593868,'756 delivered'),('Tab32',313004,'756 delivered')]):
    top=195+31*i
    text(44,top+8,method,11.5,'bold',ink)
    bar(119,top-3,233,12,value/4784989,main if i in (2,3)else blue if i<2 else '#849B9D')
    text(437,top+8,f'{value:,}',10.7,'bold',ink,'r')
    text(568,top+8,tagline,10.4,'reg',mut,'r')
par(44,361,523,'Tab32 prepares all 32 possible scalar queries before the first request. Its 26,578,720 estimated setup credits are separate. See page 4 for preparation-inclusive timings.',10.6,14.8,mut,end=385)
title(418,'What changed in the actual vectors')
tab(437,[114,86,76,74,73,101],['After S31','Identical','Changed','Gained','Lost','Exclusions'],[
      ['Echo E31',744,0,12,0,12],['MixU',699,45,12,0,12]],mark=(1,),rh=27)
par(44,548,524,'E31 is the compatibility option. It keeps every earlier output word. MixU chooses sparse direct evaluation, a split mass and value calculation, or a degree-13 approximation. All 756 answers equal the coordinatewise nearest BF16 words. The largest relative error was bounded below 0.718%.',11.3,15.8,end=598)
call(621,85,'WHY THE OTHER 12 COUNT AS SUCCESSFUL CHECKS',
     'The nearest BF16 vector itself exceeds the limit on each of these targets. They count as 12 impossibility proofs and zero deliveries. Both readers preserved all previous delivery opportunities.')
end('Sources    /    PREREG.md    •    evidence/scalar/scalar.csv    •    evidence/scalar/scalar-pairs.csv')

start(4,'03    /    Resources','When the extra work pays off',
      'End-to-end timing includes building a summary for each stream and reading all four queries. The experiment rotated reader order on one assigned CPU for three repetitions.')
tab(167,[100,110,106,104,104],['Reader','Seal total','Read total','Read only / s','With seal / s'],[
    ['S31','6.27 s','12.82 s','174.0','116.9'],['E31','3.15 s','7.30 s','310.7','217.1'],
    ['MixU','3.91 s','2.69 s','841.7','343.2'],['Tab32','10.35 s','1.78 s','1,276.6','187.0']],mark=(2,),rh=26)
par(44,319,524,'Rates count delivered answers. The timing harness used resident public tables, instrumented Python and no queue. The original runs are host diagnostics. They cannot predict a GPU speedup.',10.7,15,mut,end=359)
title(397,'A 512-byte first read and a three-slot backup')
rect(44,418,128,32,main)
for i in range(3):rect(176+i*131,418,128,32,blue)
for j,label in enumerate(('First record','Backup 1','Backup 2','Backup 3')):
    text(108+131*j,438,label,10.4,'bold',white,'c')
par(44,475,524,'Every scored MixU call used one record and no raw-page openings. Its largest bill was 1,116 credits. The fallback still matters. A deliberately difficult split-and-backup control needs a conservative ceiling of 24,247 credits, just 329 below the cap.',11.2,16,end=526)
par(44,557,524,'The complete histogram requires at least 12,115 bits in the worst case. The practical codec uses at most 12,251. The backup has 12,288 bits. This is a storage result for the bounded scalar alphabet.',11.2,16,end=595)
call(620,88,'PAIRING HAS A SWEET SPOT',
     'At degree 9, optimal pairing raised initial certificates from 554 to 606. Summation by parts tied it. At degree 13, pairing added no coverage here. The unpaired MixU path is the simpler candidate.')
end('Sources    /    timings/timing/summary.csv    •    codec_review/review.md    •    packing_review/review.md')

start(5,'04    /    Two key coordinates','A perfect run that did not transfer',
      'Two-dimensional keys create distinct cancellation directions. An exact reconstruction from two lines solved its development panel. A new set of matched streams exposed a gap.')
tag(44,176,'DELIVERIES OUT OF 4,352    /    EACH PANEL HAS EIGHT STREAMS')
for i,(method,m,n)in enumerate([('Stencil',2416,2072),('Twin',4352,2072),('RayBank',1904,2384),('All544',4352,4316)]):
    y=207+45*i
    text(44,y+11,method,11.2,'bold',ink)
    for j,(v,col)in enumerate([(m,'#7AA69E'),(n,blue)]):
        bar(125,y-6+16*j,361,10,v/4352,col)
        text(555,y+3+16*j,f'{v:,}',10.1,'bold',col if j else main,'r')
rect(125,389,10,9,'#7AA69E');text(142,398,'Matched development',10,'reg',sub)
rect(298,389,10,9,blue);text(315,398,'Frozen confirmation',10,'reg',sub)
par(44,428,524,'Each matched panel contains four distinct grouped arrays. Twin used its fallback on every confirmation stream. Of 2,256 holds, 2,244 represented feasible answers. All544 prepared all 544 query aggregates and proved 36 exclusions on that panel.',11.2,16,end=480)
title(511,'A faster finite table, with an up-front cost')
par(44,535,524,'Quartz uses 1,913 distinct single-axis ticks, directed 234-bit fractions and the more sparsely occupied axis for repeated visits. On the three known grids it preserved 13,020 answers bit for bit and 36 exclusions. Only 11 of the 24 whole packets matched.',11.2,16,end=584)
call(606,102,'THE ARITHMETIC MODEL AND THE CPU TELL DIFFERENT STORIES',
     'Estimated setup fell 61.38%. Across 96 matched builds, total CPU preparation fell from 28.56 s to 20.61 s. Quartz was faster on 91 builds. The initial public table took longer to generate. The result depends on a known finite query alphabet.')
end('Sources    /    evidence/planar/results.csv    •    evidence/quartz/effort.csv    •    timings/quartztime')

start(6,'05    /    Precision','What fits in 640 spare bytes',
      'A complete 31-slot table holds 544 entries of 28 bytes. Its remaining space can protect a few very precise projections or many narrower refinements. The first conclusive Quartz vote stays final in Band.')
tag(44,177,'SAME 640 BYTES    /    ALTERNATIVE USES')
for i,(name,n,w,amount,labels)in enumerate([
    ('Deep',2,184,'368 B','2 representatives'),('Wide',32,20,'640 B','32 x 32 extra bits per field'),
    ('Broad',64,10,'640 B','64 x 16 extra bits per field')]):
    y=198+31*i
    text(44,y+10,name,11,'bold',ink)
    rect(112,y-1,264,14,dim)
    for j in range(n):rect(112+j*264*w/640,y-1,264*w/640-.55,14,main if i==0 else blue)
    text(385,y+10,labels,10.3,'reg',sub,maxw=140)
    text(568,y+10,amount,10.2,'bold',ink,'r')
par(44,305,524,'Plus uses two deep records. Band allocates low bits instead when more classes compete. Each field stores a signed or unsigned high part and an unsigned suffix. A second test runs only if the first vote leaves the answer undecided.',11.2,15.8,end=349)
title(378,'Two panels with different evidentiary roles')
tab(396,[141,83,91,95,114],['Panel and rule','Calls','Delivered','Excluded','Unresolved'],[
  ['Precision / Quartz','4,352','4,268','0','84'],['Precision / Plus','4,352','4,302','34','16'],
  ['Precision / Band','4,352','4,310','42','0'],['New / Quartz','2,176','1,928','0','248'],
  ['New / Plus','2,176','1,932','4','240'],['New / Band','2,176','2,052','124','0']],mark=(2,5),rh=23)
par(44,586,524,'The eight precision streams guided Band’s design. Its new test comprised four streams in two constructed pairs. All 248 designated hard cases were decided, split evenly between feasible answers and mathematically impossible targets.',11.2,16,end=635)
par(44,666,524,'This cost 13.21% more online credits and 2.99% more estimated work including setup. On this host, delivered answers per CPU second fell from 2,865 to 2,808. Completion and speed are distinct objectives.',11.2,16,end=710)
end('Sources    /    evidence/edges/cost.csv    •    evidence/edges/directed.csv    •    timings/edgeclock')

start(7,'06    /    Counterexample','The entire summary can agree',
      'Two different synthetic inputs require opposite decisions at q = (1, 0). The independent checker reconstructed every Band byte from the physical rows. The two complete packets are identical.')
tag(44,170,'WHAT SURVIVES COMPRESSION    /    EXACT BYTE COMPARISON')
for i,(a,b0,txt,col)in enumerate([('41 bytes','differ in the raw wires','20,480 bytes each',blue),
        ('512 of 544','mass centers differ','before rounding',main),
        ('0 bytes','differ in the summary','15,872 bytes each',rust)]):
    x=44+179*i
    rect(x,184,166,85,fog if i<2 else soft)
    text(x+10,212,a,18,'sb',col)
    text(x+10,236,b0,10.4,'bold',ink,maxw=149)
    text(x+10,254,txt,10,'reg',mut)
title(306,'How a single bit of the decision disappears')
par(44,332,524,'Let D be the positive weight sum and N one of four equal signed sums. In units of the least BF16 subnormal, r = 2^126 N / D lies strictly between one half and one. The only nearest answer has all four BF16 words equal to hexadecimal 0001.',11.4,16.4,end=384)
rect(44,407,524,55,ink)
text(306,432,'sign(optimal error - 0.1) = sign(10 D - 11 x 2^126 N)',12.5,'mono',white,'c',498)
text(306,450,'Exact integer enclosures determine each sign.',10.2,'reg',light,'c')
tab(486,[102,186,107,129],['Input','Offset from 0.1','Truth','Band vote'],[
   ['Lower','-1.38135 x 10^-34','Feasible','HOLD'],
   ['Upper','+9.23923 x 10^-34','Impossible','HOLD']],rh=27,sz=10.9)
par(44,594,524,'Offsets here are rounded for reading. Full integer brackets are in the verification receipt. Equal bytes and equal public inputs force the same answer from a deterministic reader limited to this stored state.',11.2,16,end=636)
call(654,64,'THE SAFE DECISION',
     'Any definitive vote would be wrong for one input. An honest hold preserves both cases.',True)
end('Evidence    /    alias_review/independent.json    •    records/ridge    •    scripts/check_pair.py')

start(8,'07    /    The repair','Keep the exceptions once',
      'Ridge can store two high-precision representative sums and a common list of up to four off-line rows. It reuses the original 400 spare bytes in the last slot.')
rect(44,171,524,74,fog)
for i,(x,w,label,col)in enumerate([(44,240,'184 B   /   representative 1',blue),(285,240,'184 B   /   representative 2',main),(526,42,'32 B',rust)]):
    rect(x,171,w,29,col);text(x+w/2,190,label,9.6,'bold',white,'c',w-4)
par(56,220,494,'Subtract the exceptional rows at the old query. Translate the remaining group with one signed floor. Add back the same rows with their actual new weights.',10.7,14.4,sub,end=238)
title(285,'When the two inputs become distinguishable')
tab(303,[102,120,112,91,99],['Exceptions','Band diff.','Ridge diff.','Lower','Upper'],[
    ['1 to 4 rows','0 bytes','62 bytes','YES','Impossible'],
    ['5 rows','0 bytes','0 bytes','HOLD','HOLD']],mark=(0,),alert=(1,),rh=27)
par(44,409,524,'Each count is a separate pair with the same projected target at (1, 0). At five, even the complete Ridge summaries agree. The fifth-row failure proves a limit of this allocation. A different encoding could spend its space differently.',11.3,16,end=450)
title(492,'Separate six-stream test')
par(44,517,524,'Across 3,264 queries, Band made 3,230 deliveries and proved 32 exclusions. Ridge gained one delivery and one exclusion, leaving no holds. Only those two calls needed its new path. Both had zero translation.',11.3,16,end=560)
par(44,593,524,'Eight extra signed controls forced nonzero odd translations and used at most 2,606 credits. The independent checker rejected 48 record changes. The earlier 21,787 calls were unchanged in verdict and output words.',11.3,16,end=636)
call(664,54,'INTEGRATION STATUS',
     'Experimental. Validate more geometries and charge preparation before adoption.')
end('Sources    /    evidence/edges/opposites.csv    •    evidence/shifted.json    •    ridge_math/REVIEW.md')

start(9,'08    /    Review plan','What the crew should verify next',
      'The result concerns four output values and fixed integer alphabets. Real V72 stays on HOLD. No GPU or model tests ran. The archived 407 path and paused #426 remain outside this evaluation.')
for i,(tagline,heading,body)in enumerate([
    ('ASTRA','Rebuild the deciding pair first','Reconstruct the 544 addresses from the physical wires. Check the two strict signs before using the saved ledger. Compare all bytes. Confirm both fifth-row holds, then challenge the signed translation guards.'),
    ('COBALT / NEON','Carry the same opportunity into each control','Compare fixed K8 and progressive precision with the same value-first option. Match raw access, fallback policy, proof effort and setup charges. Preserve per-head evidence and all losses. These scalar outcomes cannot establish a model result.'),
    ('CLOUD SEEDER','Keep two scalar routes available','Choose E31 when earlier words must stay identical. Use MixU as the efficiency candidate. Ask for an independent receiver replay before either integration. Keep the fifth-row pair as a mandatory regression.')]):
    y=171+i*116
    tag(44,y,tagline)
    text(44,y+23,heading,14,'sb',ink,maxw=522)
    par(44,y+45,522,body,11.1,15,end=y+84)
line(44,507,568,507)
title(538,'Offline replay')
rect(44,553,524,81,ink)
for i,cmd in enumerate(('python3 -IBS replay.py','python3 -IBS scripts/check_pair.py','python3 -IBS replay.py --full --jobs 1')):
    text(58,574+i*21,cmd,11.2,'mono',white)
par(44,659,524,'Check the separate archive digest first. Run these commands in the extracted package on Linux. The numerical replay uses the Python standard library and local shell tools. See README.md for timing, dependencies and individual jobs.',11,15,end=703)
text(44,721,'Debian 13    /    CPython 3.12.14    /    shared Cloud CPU    /    external review pending',10.1,'bold',main)
end('Scope and provenance    /    STATEMENT.md    •    CLAIM.json    •    HISTORY.md    •    HANDOFF.md')
c.save()
print(dest)
