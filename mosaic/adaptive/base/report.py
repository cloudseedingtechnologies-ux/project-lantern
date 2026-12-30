"""Render the private note from this release's verified results (ReportLab, DejaVu)."""
import sys,json,csv
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as color
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
K=Path(__file__).parent
dat=json.loads((K/'evidence/report/totals.json').read_text());g=dat['groups'];y=g['all']
old=json.loads((K/'evidence/legacy/summary.json').read_text())
tim=json.loads((K/'evidence/report/observed.json').read_text())
if y['join']!={'HOLD>YES':12,'YES>YES':1378,'IMPOSSIBLE>IMPOSSIBLE':18} or dat['sizes']['mosaic']!=66013 or old['distinct']['rows']!=5248:raise ValueError()
for n,f in [('b','Sans-Bold'),('r','Sans'),('h','Serif'),('m','SansMono')]:
    fm.registerFont(TTFont(n,'/usr/share/fonts/truetype/dejavu/DejaVu'+f+'.ttf'))
W,H=636,836
p=Canvas(sys.argv[1],pagesize=(W,H),invariant=1)
p.setTitle('Lantern Mosaic | Twelve decisions recovered')
p.setAuthor('Cloud Seeder and the Constellation Crew')
ink='#152D3C';teal='#00685D';mut='#455F69';light='#E6F3F0';gold='#994913';pale='#FCF0E3';line='#CEDBD9'
def box(x,t,w,h,c):
    p.setFillColor(color(c));p.rect(x,H-t-h,w,h,stroke=0,fill=1)
def txt(x,t,v,s=10,fn='r',c=ink,align='l'):
    p.setFont(fn,s);p.setFillColor(color(c))
    w=fm.stringWidth(v,fn,s)
    xx=x if align=='l' else x-w if align=='r' else x-w/2
    if xx<18 or xx+w>W-18:raise ValueError([v,xx,w])
    p.drawString(xx,H-t,v)
def body(t,a,sz=10.4,x=42,w=552,col=ink,gap=15):
    for q in simpleSplit(a,'r',sz,w):txt(x,t,q,sz,'r',col);t+=gap
    return t
def title(i,title,section):
    box(0,0,W,6,teal)
    txt(42,36,'PROJECT LANTERN     /     MOSAIC    1.0',9,'b',teal)
    txt(594,36,f'{section}     /     0{i}',9,'b',mut,'r')
    box(42,50,552,.9,line)
    txt(42,91,title,24,'h')
    box(42,789,552,.85,line)
    txt(42,809,'CONSTELLATION CREW     •     29 DEC 2026     •     PRIVATE RESEARCH',8,'b',mut)
    txt(594,809,'SYNTHETIC CPU     /     REAL V72 HOLD',8,'b',teal,'r')
def sub(t,s):txt(42,t,s,13,'b',teal)
def table(t,widths,heads,rows,hi=-1,h=26):
    if sum(widths)!=552:raise ValueError(widths)
    for i,row in enumerate([heads]+rows):
        if i==0 or i==hi or i%2==0:box(42,t,552,h,ink if i==0 else light if i==hi else '#F2F6F6')
        x=42
        for j,(a,w) in enumerate(zip(row,widths,strict=True)):
            ft='b' if i==hi or i==0 else 'r';fs=9.2 if i else 8.7
            if fm.stringWidth(str(a),ft,fs)>w-9:raise ValueError([a,w])
            txt(x+7 if not j else x+w-7,t+h/2+3.3,str(a),fs,ft,'#FFFFFF' if i==0 else teal if i==hi else ink,'r' if j else 'l')
            x+=w
        t+=h
    return t
def end(t):
    if t>796:raise ValueError(t)
    p.showPage()
title(1,'Twelve decisions recovered','RESULTS')
body(119,'Compass withheld 12 of 1,408 fresh requests. Mosaic certified every one of those 12. All 1,378 earlier deliveries stayed accurate and all 18 strict exclusions survived. The relative Euclidean limit remained exactly one tenth.')
box(42,173,552,81,light)
for x,v,s in [(57,'1,390','SIGNED NEAREST ANSWERS'),(282,'18','STRICT EXCLUSIONS'),(467,'0','UNRESOLVED')]:
    txt(x,212,v,25,'b',teal);txt(x,236,s,8.2,'b',mut)
sub(285,'Where the new answers came from')
table(301,[145,67,83,86,91,80],['Fresh panel','Calls','Compass¹','Mosaic¹','Excluded','Added'],[
    ['Aligned strips','768','750','750','18','0'],['Staggered strips','384','372','384','0','12'],
    ['Exact-zero controls','128','128','128','0','0'],['Irregular controls','128','128','128','0','0'],
    ['All four panels','1,408','1,378','1,390','18','12']],5)
body(477,'¹ Deliveries. All 12 new answers came from the Shoal family, three each at 2, 4, 8 and 16 moved sites. The eight irregular streams used the existing Compass reader after paying for the new screen.',9.4,col=mut,gap=13)
sub(531,'A separate result for previously successful answers')
body(554,'The historical check rebuilt 5,376 calls. Removing 128 repeated addresses left 5,248 distinct input and query pairs. All 5,065 signed answers retained their bytes, and 183 exclusions matched. Query charges and risk flags also matched. Historical labels were reused. The new screen adds preparation work.')
box(42,629,552,85,pale)
txt(55,649,'Two groups of twelve',11,'b',gold)
body(668,'Mosaic also changed 12 already accurate Shelf outputs. They lacked signed nearest proofs under Compass. All 12 now match the independently established nearest words. Every previously proved fresh vector kept its original words.',9.8,55,520,ink,14)
end(body(743,'Scope • A single fresh seed, 88 synthetic streams and 16 queries per stream. Some streams form deliberately related pairs. The result does not establish coverage on arbitrary model inputs.',9.6,col=mut,gap=14))
title(2,'Cancellation without row pairing','METHOD')
body(119,'Each wire contains 2,048 rows. Each row holds two integer key coordinates and four integer value ticks. One tick is 1/128. A legal query q has integer coordinates with 1 ≤ ‖q‖₁ ≤ 16.')
sub(177,'1   Build a template before seeing the queries')
body(200,'Let H(p) store a count and four signed sums at the physical key p. Reconstruct four complete strips B, each with 256 sites. Missing values can be guessed because the reader records the entire signed difference. Verification reconstructs all five physical fields at every key.')
box(42,252,552,66,light)
txt(318,278,'C(p) = H(p) − B(p)                 s = q · p',15,'h',teal,'c')
txt(318,303,'A(q) = ∑ B(p) exp(q · p / 512) + ∑ Cₛ exp(s / 512)',13,'h',teal,'c')
body(339,'Here Cₛ sums the corrections whose scores equal s. The first sum runs over keys and the second over distinct scores. Cancel a group only when all five entries vanish. The mass correction is essential even when the signed values cancel.')
sub(406,'2   Recover exact zeros and half-way ties')
body(429,'For one lane let T be its total tick sum. If every score class of count c and lane sum v satisfies 2,048 v = cT, the weighted answer is exactly T / 262,144. The narrow reader checks this identity per site and per coordinate projection. It uses each witness only when the query respects that projection.')
body(498,'Disabling those witnesses left 64 exact-zero requests unresolved and 103 tie-panel deliveries without a signed nearest proof. The full reader settled all 412 midpoint coordinates. Twelve other targets were nonzero yet so tiny that their nearest magnitudes were all zero. Their best possible relative error is exactly 100%.')
sub(578,'3   Certify the actual result')
box(42,595,552,61,light)
txt(318,619,'D = A₀(q) > 0             N = A₁…₄(q) / 128             y = N / D',12,'r',teal,'c')
txt(318,644,'100 ‖N − Dz‖² ≤ ‖N‖²',15,'b',teal,'c')
body(679,'For the output vector z, equality passes. A true zero requires an exactly zero vector. If even the coordinatewise nearest BF16 words fail strictly, no finite BF16 answer can pass. Ambiguous evidence yields a hold. There is no floating-point tolerance cushion.')
end(body(747,'The arithmetic proof and limitations are in ERROR.md. The new narrow and wide packet bounds are 2,535 and 4,583 bytes. Unsupported geometries can fall back during preparation.',9.6,col=mut,gap=14))
title(3,'The cost of a decision','ACCOUNTING')
body(120,'The comparison includes one public bank start per stream, preparation, unsuccessful searches and query charges. All rows use the same 88 physical streams. Logical reads count 512-byte visits plus public reads and input scans.')
table(171,[201,122,120,109],['Measure','Compass','Mosaic','Change'],[
    ['Public bank credits','3,445,992','1,436,632','−58.31%'],
    ['Preparation credits','8,827,494','4,111,158','−53.43%'],
    ['Query credits','22,273,027','20,996,163','−5.73%'],
    ['Total credits','34,546,513','26,543,953','−23.16%'],
    ['Logical bytes read','42,859,762','36,049,710','−15.89%'],
    ['Prepared packet bytes¹','1,396,736','357,404','−74.41%']],4)
body(373,'¹ Sum of the actual stored lengths across streams. Compass allocates padded packets. This comparison does not measure the Python heap or accelerator traffic.',9.4,col=mut,gap=13)
sub(425,'Most of the saving happened before the first query')
body(448,'The screen reduced modeled cold cost on 80 of 88 streams. All eight irregular streams paid for it and then used Compass. That group cost 5.80% more and read 4.02% more. Peak fresh use was 21,870 of 24,576 credits, 15 visits, 503-bit multiplier inputs and 993-bit results. The 99th percentile rose slightly from 21,630 to 21,666 credits.')
sub(531,'What did merging equal scores buy?')
body(554,'Grouping 19,872 signed corrections left 16,601 exponential factors. All 490 fully cancelled score groups vanished. An otherwise identical direct reader achieved the same decisions and proofs. Merging saved 237,705 credits overall, or 1.12% of direct query work. It helped 425 requests and cost extra on 855. The other 128 used Compass.')
box(42,625,552,96,light)
txt(56,647,'Observed Python time on shared CPU',11,'b',teal)
body(666,'Median query time was 11.78 ms for Mosaic and 18.78 ms for Compass. The respective p95 values were 24.14 and 25.26 ms. Summing setup and query samples gave 24.42 and 28.22 seconds. Other panels ran concurrently.',9.8,56,515,ink,14)
end(body(747,'Shared CPU timings exclude bank construction, proof generation, hashing for the archive, I/O and offline checks. The credit model prices bank startup. No GPU speedup is inferred.',9.6,col=mut,gap=14))
title(4,'What the archive must keep','EVIDENCE')
body(119,'Write the stream and packet identity once, retain each signed query and decision, and keep an ordered reference to its evidence. Compress the remaining columns. A receiver verifies the bytes and the complete reconstructed rows against a separately supplied commitment.')
sub(183,'A pair that defeats a words-only archive')
box(42,200,552,83,pale)
txt(58,223,'ms24 and ms25     /     q = (−1, 0)     /     nearest BF16',10,'b',gold)
txt(58,247,'0000   8004   8000   0004',14,'m',ink)
txt(58,269,'ms24   DELIVER                                        ms25   STRICT EXCLUSION',10,'b',gold)
body(305,'The two input streams differ. Relative error minus 1/10 was approximately −1.72 × 10⁻¹⁵¹ and +6.67 × 10⁻¹⁵². Six such pairs survived compression. All 12 new Shoal deliveries were inside the limit by only 6.57 × 10⁻¹⁵³ to 2.45 × 10⁻¹⁵².')
sub(372,'Stored decision bytes across four fresh ledgers')
for i,(k,label) in enumerate([('fixed','Fixed binary'),('jsonl_deflate','JSONL + DEFLATE'),('columns','Columns'),('fixed_deflate','Binary + DEFLATE'),('mosaic','Mosaic')]):
    t=403+i*28;n=dat['sizes'][k];txt(42,t,label,10,'b' if k=='mosaic' else 'r')
    box(182,t-10,330*n/160844,11,teal if k=='mosaic' else '#7998A7')
    txt(592,t,f'{n:,}',10,'m',ink,'r')
body(547,'Mosaic used 66,013 bytes, 9.47% less than compressed fixed binary. Plain JSONL used 484,316. Each format includes four reference pins and all 1,408 proof digests. The compressed proof records add 207,801 bytes separately. Preserve the input sources too.',10.2)
sub(615,'What the crew can verify')
body(638,'Two numerical checks used the original rows. One grouped scores with Euler enclosures. A second summed rows directly with a Taylor table and checked both neighboring BF16 midpoints. All decisions agreed. The code exercised 240 budget controls and 22 different archive checks. Round trips preserved the fresh and historical records.')
end(body(720,'Next test • Freeze a query rule that skips grouping when few score collisions are possible. Test it on a new irregular panel against both frozen readers and include the full cost of deciding when to skip.',10.5,col=teal,gap=15))
p.save()

