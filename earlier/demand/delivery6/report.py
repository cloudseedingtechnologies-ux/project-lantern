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
dest=Path(sys.argv[1])if len(sys.argv)>1 else root/'output/pdf/Lantern-Desktop-Demand-v1.0.0.pdf'
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
for label,file in [('reg','noto/NotoSansDisplay-Regular'),('bold','noto/NotoSansDisplay-Bold'),
        ('ser','noto/NotoSerifDisplay-Regular'),('sb','noto/NotoSerifDisplay-Bold'),('mono','dejavu/DejaVuSansMono')]:
    pm.registerFont(TTFont(label,'/usr/share/fonts/truetype/'+file+'.ttf'))
ink='#102F38';sub='#34545D';mut='#4B646C';main='#006E66';wash='#E2F1EC';fog='#F0F4F3'
rust='#A2452A';soft='#FAEAE1';sun='#F1B94F';lite='#FFF4D9';edge='#C4D5D2';white='#FFFFFF'
light='#BEE0D9';aqua='#77D1BA';blue='#1C5668';dim='#DEE7E8';dark='#0E3039'
c=Canvas(str(dest),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('Lantern | How often will you ask?')
c.setAuthor('Constellation Crew | Codex Desktop, Cloud CPU study')
c.setSubject('Exact scalar attention, query reuse and why the denominator matters')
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
    tag(44,34,'LANTERN    /    DESKTOP    +    DEMAND    1.0.0')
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
data=root if (root/'tables/headline.json').exists() else root/'stage'/'Lantern-Desktop-Demand-v1.0.0'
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
start(1,'Research brief','How often will you ask?',
      'When one stream will serve just four queries, computing only those four saves most of the arithmetic. Reuse all 32 addresses and precomputation wins.')
rect(44,163,524,150,dark)
text(63,189,'FOUR CALLS PER STREAM    /    64 NEW STREAMS',9.8,'bold',aqua)
text(61,246,'58.77%',42,'sb',white)
text(64,271,'fewer arithmetic credits',12,'bold',light)
text(64,290,'Branch102 against EagerReuse',10,'reg',light)
line(281,186,281,292,'#44726E')
text(307,215,'100.04 ms vs 159.68 ms',17,'sb',white)
par(308,242,233,'Median CPU time fell 37.35% in this Python test. The on-demand reader touched more summary records.',10.8,15,light,end=290)
title(354,'The answer stayed the same')
par(44,379,524,'All four signed readers agreed with the independent reference on every decision and delivered word. The prior panel and new draw share no raw streams. The combined count is descriptive.',11.3,16,end=425)
tab(442,[165,73,83,100,103],['Panel','Calls','Valid','Impossible','Unresolved'],[
    ['New draw','2,048','1,889','159','0'],['Prior evidence','13,152','12,355','797','0'],
    ['Distinct requests','15,200','14,244','956','0']],mark=(2,),rh=26)
title(592,'Keep the exact counts')
par(44,616,524,'Two streams can have the same nonzero rows, the same nearest output and matching count moments through degree 38, yet lie on opposite sides of 10%. Three 512-byte records suffice to store all grouped counts and sums exactly.',11.3,16,end=675)
line(44,689,568,689)
tag(44,712,'SYNTHETIC SCALAR ATTENTION     /     CLOUD CPU     /     REAL V72 ON HOLD')
end('Constellation Crew   •   Cloud Seeder, Astra, Cobalt / Neon, Carbon, Codex CLI and Desktop')

start(2,'01    /    Regimes','The two crossover points differ',
    'The arithmetic model and a CPU clock answer different questions. Each point includes building 64 summaries and issuing the first H requests for each one.')
pref=table('tables/prefix.csv')
tm=table('tables/timing.csv')
def series(rows,m,k,unit):
    return [int(r[k])/unit for r in rows if r['method']==m and int(r['H'])>0]
tag(44,163,'A     /     NUMERICAL CREDITS, MILLIONS')
key(328,163,'EagerReuse',rust);key(428,163,'Branch102',main)
for y,rows,k,u,vals,fence in [(184,pref,'cold',1000000,[0,3,6,9],26.5),(408,tm,'cpu_median_ns',1000000,[0,150,300,450],9.5)]:
    x=80;w=465;h=141
    axes(x,y,w,h,vals)
    a=x+w*(fence-1)/31
    line(a,y,a,y+h,ink,.9)
    for m,col in [('EagerReuse',rust),('Branch102',main)]:
        xyline(series(rows,m,k,u),x,y,w,h,0,vals[-1],col,(1,4,16,32))
    if y<200:
        text(a-7,247,'26 to 27',9.6,'bold',ink,'r')
        tag(44,386,'B     /     MEDIAN CPU MILLISECONDS, SEVEN ROUNDS')
        key(328,386,'EagerReuse',rust);key(428,386,'Branch102',main)
    else:text(a+8,435,'9 to 10',9.6,'bold',ink)
text(313,584,'H     /     queries per stream in the supplied order',10.2,'bold',sub,'c')
call(607,99,'DISTRIBUTION MATTERS',
    'At 32 calls, Branch102 still used fewer credits on 38 of 64 streams. Larger losses on the others tipped the total. CPU times overlap around nine and ten calls. Public initialization is included in A and measured separately in B.')
end('Tables   •   prefix.csv and timing.csv   •   Cost curves share their earlier requests')

start(3,'02    /    Frozen test','What changed at seal time?',
    'Each stream has 2,048 rows. The reader groups four signed values by scalar key. It does not know which of the 32 signed queries will arrive next.')
for idx,(name,desc,n,cost)in enumerate([
    ('EagerReuse','Prepare all 32 answers at seal.',7559697,148413),
    ('Branch102','Plan only the powers needed by occupied keys.',2094281,6692641),
    ('Line102','Generate both chains of powers on demand.',2050087,8359201)]):
    y=170+idx*70
    text(44,y,name,11.2,'bold',ink)
    text(140,y,desc,10.2,'reg',sub,maxw=315)
    text(568,y,f'{(n+cost)/1e6:.3f} M',10.4,'bold',ink,'r')
    rect(44,y+12,524*n/11000000,15,blue);rect(44+524*n/11000000,y+12,524*cost/11000000,15,main if idx!=1 else '#29AA89')
    if idx==1:rect(44+524*n/11000000,y+12,524*cost/11000000,15,main)
key(44,368,'Seal',blue);key(114,368,'32 queries per stream',main)
text(568,368,'Credits exclude the common 1,316 startup',9,'reg',mut,'r')
title(408,'Every method paid for its own work')
tab(425,[135,101,102,94,92],['At H = 4','Total credits','CPU ms','Reads','Zero signs*'],[
    ['EagerReuse','7,578,571','159.68','256','0'],['Line102','3,289,009','100.95','792','0'],
    ['Branch102','3,124,883','100.04','936','0'],['Safe102','3,220,773','103.16','816','0'],
    ['Swift estimate','2,714,416','112.53','880','22']],mark=(2,),rh=24)
par(44,591,524,'* Disagreements with signed nearest words. A changed zero sign makes no numerical error. Reads count 512-byte summary records, excluding public tables.',10.4,14,mut,end=629)
call(636,85,'KEEP THE COMPETITIVE BASELINE',
     'Swift spent fewer credits here with a favorable initialization estimate. On prior data it withheld 18 feasible answers and 18 strict exclusions. Safe102 picks a schedule at seal using only occupancy and the mask.',True)
end('Tables   •   methods.csv, prefix.csv, timing.csv and repairs.csv   •   H denotes calls per stream')

start(4,'03    /    Counterexample','Identical words, opposite decisions',
    'Only the keys attached to zero-valued rows change. Both streams retain all 257 keys and the same 266 nonzero rows. Their unnormalized numerators agree exactly.')
rect(44,159,524,95,fog)
tag(59,180,'SAME IN BOTH STREAMS')
text(59,205,'Count moments 0 through 38     •     Query tick +1',13.3,'sb',ink)
text(59,233,'Nearest BF16 words     0001   0000   0000   0000',11.6,'mono',main)
title(294,'A difference beyond a decimal display')
par(44,318,524,'The signed gap is the relative error of the nearest vector minus 1/10. Zero is the inclusive boundary. The plot rescales the gap by ten to the power 83.',11.3,16,end=360)
x=305
rect(74,393,231,34,wash);rect(305,393,231,34,soft)
line(x,377,x,444,ink,1.3)
for v,t,col in [(-1.63761,'A   -1.638',main),(1.11064,'B   +1.111',rust)]:
    a=x+v*110;dot(a,410,5,col)
    text(a,384,t,10.9,'mono',col,'c')
text(x,463,'0',10.4,'bold',sub,'c')
text(110,463,'Valid',11,'bold',main,'c')
text(449,463,'Impossible',11,'bold',rust,'c')
par(44,509,524,'At the first target, the nearest word passes. At the second, even this best vector fails. No other BF16 vector can rescue it. Integer endpoint checks establish both signs.',11.4,16,end=553)
call(568,84,'WHAT THE PAIR RULES OUT',
    'A deterministic reader using just those shared facts cannot decide both correctly. It can safely abstain. Exact per-key counts distinguish this pair. One active lane already suffices for a different pair matching degrees 0 through 29.')
par(44,682,524,'Try joint39_0.bin and joint39_1.bin with query 1 in the reader kit. Both are physical inputs. These constructed probes are separate from the blinded panel.',10.8,15,mut,end=712)
end('Proof   •   bounded/certificate.json and records/contacts/contacts.json   •   Display values rounded')

start(5,'04    /    Information','When can moments replace counts?',
    'This separate diagnostic gives the reader a high-precision numerator and only a prefix of the denominator moments. All proofs use directed bounds and the same 10% test.')
title(177,'Requests left undecided')
tab(196,[99,103,104,100,118],['Degree','Bytes','New holds','Prior holds','New changes*'],[
    ['8','45','22','306','419'],['16','145','0','262','384'],['28','401','0','192','384'],
    ['38','711','0','100','348'],['44','938','0','36','128'],['48','1,107','0','16','128'],['52','1,291','0','0','128']],mark=(1,),alert=(6,),rh=26)
par(44,428,524,'* Newly tested requests where the delivered vector was valid but differed from the signed nearest words. A matching decision alone does not establish exact rounding.',10.6,15,mut,end=464)
title(499,'The relevant alternative is inexpensive')
for j,(label,w,col)in enumerate([('Degree 16',145,main),('All 257 counts',386,blue),('Degree 52',1291,rust)]):
    y=530+29*j
    text(44,y,label,10.5,'bold',ink)
    bar(165,y-9,316,10,w/1291,col)
    text(568,y,f'{w:,} B',10.5,'bold',col,'r')
call(624,92,'DECISION',
    'Store counts directly when exact recovery matters. This comparison uses one signed fixed-width encoding for each moment. An inconclusive series interval can remain even when exact moments would determine all counts.')
end('Diagnostic   •   records/moments   •   Bytes exclude the known total and all numerator data')

start(6,'05    /    Representation','Three records to store the groups',
    'There are too many different exact grouped states for two records. A prefix code reaches three. A different layout can answer queries from at most four records.')
tag(44,167,'FIXED-LENGTH OR PREFIX-FREE REPRESENTATIONS    /    BITS')
for i,(t,v,col)in enumerate([('Information limit',12115,ink),('Three payload',12243,main),('Three capacity',12288,blue),('Four payload',16178,rust)]):
    y=197+i*31
    text(44,y,t,10.3,'bold',ink);bar(165,y-9,327,11,v/16384,col)
    text(568,y,f'{v:,}',10.4,'bold',col,'r')
par(44,325,524,'The three-record payload is within 128 bits of the minimum. The bound counts every physically attainable set of counts and sums. It does not apply to returning only a decision.',11.1,15.5,end=372)
line(44,388,568,388)
title(423,'Four reduces reads and adds arithmetic')
tab(440,[160,111,110,143],['Main panels','Branch102','Four','Change'],[
    ['Record visits','76,368','41,632','45.49% fewer'],
    ['Query credits','70,504,789','78,943,821','11.97% more'],
    ['Worst-case ceiling','23,705','24,473','768 extra']],mark=(0,),alert=(1,),rh=27)
par(44,570,524,'The live layout fits under the 24,576-credit limit with 103 to spare. The bound treats fixed bit-field extraction as structural. The separate parser checked 1,631 saved packet pairs, including the 16 extra controls.',11.2,15.5,end=619)
call(635,82,'THE DECODER HAS A COST',
    'On the new set, Four took 903.87 ms against 416.88 ms for Branch102 in a separate Python test. Choose it when the record limit matters. Three remains an offline transport option.',True)
end('Evidence   •   parcel_check, parcels and records/packNew   •   512 bytes per record')

start(7,'06    /    Exact restarts','When a lookup helps',
    'A costly refinement walks 256 steps at high precision. A public table can supply an intermediate step exactly. The experiment checked every affected call on both panels.')
tab(167,[132,98,93,100,101],['High policy','Public B','Start','New total','Read B*'],[
    ['Branch102','1,328','1,316','8,788,238','164,672'],['Tail','1,328','1,316','8,697,690','164,672'],
    ['First2','44,168','20,206','8,261,622','886,568'],['First3','65,588','29,651','8,236,357','902,192'],
    ['Common','69,624','189,516','8,474,098','749,712']],mark=(3,),rh=27)
par(44,350,524,'* Public bytes read on the 2,048 new queries. The total includes one public startup plus every seal and query, in numerical credits. These policies followed the draw.',10.6,15,mut,end=396)
title(421,'The tariff improved more than the clock')
par(44,448,524,'First3 shaved 6.28% from total credits. Public reads grew by a factor of 5.48. Median CPU time in nine cold batches fell from 397.97 to 390.34 ms, with overlapping ranges. Small query magnitudes were common in this test.',11.2,16,end=505)
par(44,530,524,'Common reduces the theoretical query ceiling to 20,692. Its fixed directory saves work only if reused. Paying the one-time 2,692,502-credit design cost in each panel erased the savings on both.',11.2,16,end=588)
call(610,100,'WHY THE ARCHIVE CHECK MATTERS',
     'Increasing a single public correction by one changed the denominator by one unit, while the decision and words remained identical. Reconstructing and comparing the table rejected the altered copy. Output agreement alone would miss the change.',True)
end('Post-reveal comparison   •   qstride   •   84 new and 786 prior high calls with seven policies')

start(8,'07    /    Independent replay','How to challenge this result',
      'Begin with the unmodified private ZIP and separate checksum. Use a fresh extraction. The numerical code needs Python 3.12 or 3.13 with the standard library.')
rect(44,165,524,149,dark)
text(59,188,'FROM THE EXTRACTED ROOT',9.8,'bold',aqua)
for i,s in enumerate(['sha256sum -c SHA256SUMS','python3 -IBS portable/demo.py --self-test',
    'python3 -IBS portable/demo.py portable/samples/joint39_0.bin 1',
    'python3 -IBS portable/demo.py portable/samples/joint39_1.bin 1',
    'python3 -IBS replay.py --full --jobs 1 --out ../demand-check']):
    text(59,212+19*i,s,10.2,'mono',white,maxw=494)
for j,(t,z)in enumerate([
    ('Recompute from the original rows','Compare the original digest, query order, exact numerator and denominator bounds, packet fields, all four words and every debit. Then replay at zero and one credit short.'),
    ('Try the opposite regime','Test short and long reuse on the same streams. Count failed attempts, public initialization and record reads. Preserve all losses and separate exact word changes from numerical failures.'),
    ('Keep the scopes separate','The experiment covers four values, bounded scalar keys and 32 signed ticks. A query denial gives no result. It remains open whether a new distribution or a multidimensional model benefits.')]):
    y=359+96*j
    tag(44,y,f'0{j+1}')
    text(76,y,t,14.2,'sb',ink)
    par(76,y+23,488,z,11.2,15.5,sub,end=y+69)
call(644,74,'STATUS',
    'Cloud CPU only. Real V72 remains on HOLD. Archived 407 stays quarantined and #426 stays paused. The original streams and failures are preserved.')
end('Scope   •   Desktop Demand 1.0.0   •   Independent checks are welcome')
c.save()
