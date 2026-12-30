"""Render the private note from this release's verified results (ReportLab, DejaVu)."""
import sys,json,csv
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as color
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
K=Path(__file__).parent
a=K/'evidence/analysis'
g=json.loads((a/'totals.json').read_text())
arms=g['new']['arms']
times=json.loads((a/'new-times.json').read_text())
def fmt(i):return f'{i:,}'
if arms['frozen']['saved']!=315181 or g['edge']['certified_gain']!=502:raise ValueError()
for n,f in [('b','Sans-Bold'),('r','Sans'),('h','Serif'),('m','SansMono')]:
    fm.registerFont(TTFont(n,'/usr/share/fonts/truetype/dejavu/DejaVu'+f+'.ttf'))
W,H=636,836
p=Canvas(sys.argv[1],pagesize=(W,H),invariant=1)
p.setTitle('Lantern Mosaic | When does a merge pay?')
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
    txt(42,36,'PROJECT LANTERN     /     MOSAIC    1.1',9,'b',teal)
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
title(1,'When does a merge pay?','RESULTS')
body(122,'On 1,152 fresh irregular requests, Mosaic 1.1 kept every v1 answer, down to the sign of zero. It used 1.76% fewer query credits. The total fell 1.40% after charging stream preparation and table setup.')
box(42,171,552,83,light)
for x,v,s in [(56,'954','CHEAPER THAN V1'),(255,'198','SAME COST'),(431,'0','MORE EXPENSIVE')]:
    txt(x,212,v,26,'b',teal);txt(x,235,s,8.8,'b',mut)
sub(286,'Five readers on the same 72 streams')
labels=['v1, ungrouped','v1, frozen','Single scan, grouping','Split sums, ungrouped','Mosaic 1.1']
modes=['direct','frozen','fused','split','adaptive']
table(303,[169,110,113,79,81],['Reader','Query credits','With setup','Median ms','Sum s'],
    [[n,fmt(arms[m]['query']),fmt(arms[m]['cold']),f"{times[m]['median_ns']/1e6:.2f}",f"{times[m]['sum_ns']/1e9:.3f}"] for m,n in zip(modes,labels)],5)
body(482,'Each stream served 16 different signed queries. All five policies delivered 1,152 accurate vectors. The candidate reached 21,601 of 24,576 allowed credits and 15 of 15 visits. The serving packets and 29,420,983 modeled bytes read matched v1.',10)
sub(547,'Where the savings came from')
body(572,'Reusing coefficient checks saved 16,047 credits against v1. Accumulating high and low parts separately accounted for the other 299,134. Timing was mixed. The median query got slightly faster, while summed query time rose by 0.069 seconds on the first CPU run.')
box(42,634,552,88,pale)
txt(56,657,'The earlier answers survived',11,'b',gold)
body(677,'All 6,455 prior deliveries kept their signed BF16 words, and all 201 strict exclusions stood. Of these 6,656 distinct requests, 1,224 used fewer credits. None used more.',10,56,524)
end(body(749,'The historical replay reused the saved grades. The fresh checks used two numerical methods. CPU workers shared the machine. Arithmetic credits count operations under the frozen model and do not predict GPU speed.',9.3,col=mut))
title(2,'The price of finding a match','DECISION RULE')
body(120,'Each changed key has a signed correction for the count and four value sums. For a given query, keys with the same dot product use exactly the same integer weight. We can add their corrections first. A zero group disappears only when all five components vanish.')
sub(197,'Compare with the same split arithmetic, without merging')
table(215,[165,75,101,95,116],['Irregular panel','Calls','Cheaper','Costlier','Credits saved'],[
['Repeated score','423','423','0','+262,123'],['All distinct','601','0','601','−9,217'],['Compass control','128','0','0','0'],['Total','1,152','423','601','+252,906']],4)
body(370,'A lookup costs one credit for each site after the first. The 601 misses cost 3 to 31 credits each. A repeated score saved 27 to 2,222 credits per request, after paying for detection. All seven active families saved credits overall.')
sub(439,'A lower bound on the savings')
body(464,'Let n be the number of corrections, R the number of weight products eliminated, and J and K the live coefficients before and after grouping. Consider two completed calls on the same packet. A positive lower bound proves grouping paid for that request.')
box(42,520,552,101,light)
txt(318,547,'credits saved  ≥  26R + L(J, K) − (n − 1)',14.2,'b',teal,'c')
txt(59,574,'K ≥ 10',10,'b');txt(59,598,'L = 6(J − K)',11,'h')
txt(216,574,'J < 10',10,'b');txt(216,598,'L = 11(J − K)',11,'h')
txt(375,574,'K < 10 ≤ J',10,'b');txt(375,598,'L = 6J + 15 − 11K',11,'h')
body(647,'The bound was positive on all 423 repeated-score calls, with a minimum of 13 credits. The reader groups on actual score matches. We check this bound afterward, so the experiment includes the full cost of discovering those matches.')
end(body(723,'The proof and a sharp loss case are in COST.md. The certificate covers the Fold arithmetic model. Data structures, compression, integrity checks and offline refereeing have separate costs.',9.6,col=mut))
title(3,'What can still go wrong?','LIMITS')
sub(130,'One collision can cost five extra credits')
body(154,'I constructed a legal packet with 32 corrections and one repeated score of zero. The matching corrections touch different lanes. They remove one weight product but leave 32 live coefficients. All five readers return the same signed nearest answer.')
table(218,[208,91,110,143],['Constructed control','Frozen v1','Split only','Mosaic 1.1'],[
    ['Query credits','8,257','8,061','8,066']],1)
box(42,292,552,52,pale)
txt(318,324,'26 saved − 31 lookups = −5 credits',15,'b',gold,'c')
body(370,'This example attains the lower bound exactly. It was constructed after scoring and kept outside the fresh totals. The result rules out a universal claim that every collision beats the split-only reader.')
sub(442,'A separate threshold challenge')
body(467,'The irregular panel had no impossible targets. A second frozen draw tested 1,152 more requests using the same readers. It included 816 tied coordinates and 12 pairs whose nearest words matched even though their correct decisions were opposite.')
table(535,[151,103,97,75,126],['Panel','Delivered','Excluded','Held','Savings vs v1'],[
    ['Irregular','1,152','0','0','1.76%'],['Threshold stress','1,115','37','0','1.71%']])
body(640,'Both checks used the actual four BF16 coordinates. Equality is accepted. A true zero requires a zero answer. Strict exclusion requires proof that a nearest vector fails.')
box(42,686,552,54,light)
txt(318,720,'100 ‖y − z‖² ≤ ‖y‖²',17,'b',teal,'c')
end(body(766,'The two panels have related synthetic cases. Each percentage refers to query credits on its own panel.',9.4,col=mut))
title(4,'Cobalt’s next A100 run','MISSION 8.1')
body(120,'A separate notebook tests V72.14 against V72.13 and a dense grouped-query baseline. It measures the GPU implementation. The Mosaic study on pages 1–3 uses a different four-coordinate synthetic problem.')
box(42,171,552,54,teal)
txt(318,204,'Mission 8.1   /   archived separately',14,'b','#FFFFFF','c')
sub(263,'1   Run the five primary comparisons first')
body(287,'Use a fresh A100 session with 32 GiB free disk. Keep RUN_CONTROLS and RUN_ABLATIONS off. Select Run all and mount the authorized account. The notebook loads the pinned prep ZIP, downloads the public Qwen model and checks 40 distinct captures.')
sub(367,'2   Compare the same streams and count refusals')
body(391,'Eight distinct sequences × five layers × 28 query heads gives 1,120 heads for each Lantern arm. Start at L07 and L00, then L14, L21 and L27. Rotate all three timing arms for 15 iterations. Both Lantern controls have SuperTree off. The dense arm measures timing only.')
sub(469,'3   Bring back the receipts')
body(493,'A fresh receipt folder holds a checkpoint for each completed layer. Bring back ENGINEERING_COMPLETE plus its checksum, or the last good checkpoint and STOP on failure. Confirm the GPU has disconnected. The 10 controls and 20 ablations are optional.')
box(42,566,552,137,pale)
txt(56,591,'What this run can establish',11.8,'b',gold)
body(614,'The host check uses integer arithmetic against a rounded FP64 reference. The exact softmax target still needs independent evaluation. The 131,076-token stress case extends four positions beyond the configured context. Keep that label on the results. Serial host verification can be expensive.',10.1,56,524)
end(body(739,'Offline preflight only. No GPU or Colab credits were used here. The parent notebooks matched in all five cells. See a100/CUDA_REVIEW.md for the source audit.',9.7,col=mut))
p.save()

