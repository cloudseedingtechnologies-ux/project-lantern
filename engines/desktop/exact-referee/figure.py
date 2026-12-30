"""Render an original, deterministic SVG from the archived per-call results only."""
import hashlib,sys,json,os
from html import escape
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent
def must(u):
    if not u:raise ValueError('figure integrity')
def lines(name,digest):
    b=(ROOT/'expected'/name).read_bytes()
    must(hashlib.sha256(b).hexdigest()==digest)
    return list(map(json.loads,b.splitlines()))
def generate():
    a=lines('serial/serial.jsonl','77d8b4442c439f97d55fdd8cd3cc1e377e8875ab8bd5727c98e4ad46e04354f8')
    b=lines('comparison/rows.jsonl','4d21107c87099ced815e5bf0a3dbb4f9c28624a7a2dda0c53c55035df5859388')
    must(len(a)==len(b)==len({u['raw_sha256'] for u in a})==3708)
    counts=[Counter() for _ in range(4)];m=Counter()
    for x,y in zip(a,b,strict=True):
        must(x['raw_sha256']==y['raw_sha256'] and x['host']==y['initial'] and y['linear']['status']==x['exact'])
        for c,v in zip(counts,[y['initial'],y['integer_reduction'],y['zero_abstain'],y['linear']['status']],strict=True):
            c[x['exact'],v]+=1
        if x['host']=='PASS' and x['exact']=='FAIL':m[bool(x['host_reference'])]+=1
    table=[]
    for c in counts:
        row=(c['FAIL','FAIL'],c['FAIL','PASS'],c['FAIL','HOLD'],c['PASS','HOLD'])
        must(sum(row[:3])==1116 and c['PASS','PASS']+row[-1]==1584 and c['REFUSAL','NO DELIVERY']+c['REFUSAL','REFUSAL']==1008)
        table.append(row)
    must(table==[(252,864,0,0),(972,144,0,0),(972,0,144,108),(1116,0,0,0)] and m=={True:720,False:144})
    navy='#10283c';green='#006b62';red='#b23826';ink='#314d5d';muted='#516675';white='#ffffff'
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="790" viewBox="0 0 1360 790" role="img" aria-labelledby="t d">',
         '<title id="t">Where 864 wrong answers slip through</title>',
         '<desc id="d">Counts among 1,116 incorrect historical returns. The V72.3 reporting model flags 252 and misses 864. Exact final reduction flags 972 and misses 144. Holding all zero references defers 144 wrong and 108 accurate answers. Full input replay resolves every vote. No new native run.</desc>',
         '<defs><pattern id="miss" width="14" height="14" patternUnits="userSpaceOnUse"><rect width="14" height="14" fill="#b23826"/><path d="M-4 4L4 -4M0 14L14 0M10 18L18 10" stroke="#ce6353" stroke-width="2"/></pattern>',
         '<pattern id="held" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#f2d18c"/><circle cx="4" cy="5" r="1.45" fill="#c29440"/></pattern></defs>']
    def rect(x,y,w,h,c,id=''):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"'+(f' id="{id}"' if id else '')+'/>')
    def word(x,y,s,size=20,c=navy,b=400,anchor='start'):
        out.append(f'<text x="{x}" y="{y}" fill="{c}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{b}" text-anchor="{anchor}">{escape(s)}</text>')
    rect(0,0,1360,790,'#fcfbf8');rect(0,0,1360,8,green)
    word(54,51,'PROJECT LANTERN    /    DESKTOP NUMERICAL REFEREE',17,green,700)
    word(1306,51,'SYNTHETIC REPLAY     •     CPU ONLY',16,muted,700,'end')
    word(52,113,'Where 864 wrong answers slip through',47,navy,700)
    word(54,158,'Four ways to check the same 1,116 incorrect rc1 returns at a relative tolerance of exactly 10%.',23,ink)
    for x,color,label in [(55,green,'Flagged as wrong'),(327,'url(#miss)','Mistakenly accepted'),(647,'url(#held)','Deferred for review')]:
        rect(x,198,27,21,color);word(x+39,216,label,20,ink)
    word(54,285,'Check applied',18,muted,700)
    word(406,259,'Incorrect returns   /   count',17,muted,700)
    word(1218,263,'Correct returns',17,muted,700,'middle')
    word(1218,286,'held out of 1,584',17,muted,700,'middle')
    # Bar area 682 px. Every bar spans exactly 1,116 wrong calls.
    left=406;width=682
    for j in range(5):
        x=left+width*j/4
        word(x,288,f'{279*j:,}',16,muted,400,'middle')
        rect(x,300,1,291,'#c6d1d4')
    tags=[('V72.3 reporting model','Serial binary64 arithmetic'),('Exact final comparison','Keep the rounded reference'),('Defer zero references','Keep the exact comparison'),('Recompute from inputs','Bound the true target')]
    for i,(label,desc) in enumerate(tags):
        y=309+74*i
        word(54,y+20,label,21,navy,700)
        word(54,y+45,desc,17,muted)
        pos=left
        for j,n in enumerate(table[i][:3]):
            if not n:continue
            w=width*n/1116
            rect(pos,y,w,49,(green,'url(#miss)','url(#held)')[j],f'bar-{i}-{j}')
            word(pos+w/2,y+33,f'{n:,}',22,white if j!=2 else navy,700,'middle')
            pos+=w
        word(1218,y+33,f'{table[i][3]:,}',24,navy,700,'middle')
    rect(53,614,1254,1,'#c6d1d4')
    word(54,661,'720',34,red,700);word(143,659,'nonzero references vanished when squared.',20,navy)
    word(721,661,'144',34,red,700);word(805,659,'references were already zero.',20,navy)
    word(54,715,'3,708 indexed calls   =   1,584 correct   +   1,116 incorrect   +   1,008 refusals. Refusals have no delivered answer.',17,ink)
    word(54,752,'Source   /   rc1 stored BF16 inputs and archived returns. The V72.3 comparison is a CPU simulation of its report code.',17,muted)
    out.append('</svg>')
    v=('\n'.join(out)+'\n').encode()
    tree=ET.fromstring(v);samples={q.get('id'):q for q in tree.iter() if q.get('id')}
    for j,n in [('bar-0-0',252),('bar-0-1',864),('bar-2-2',144),('bar-3-0',1116)]:
        must(abs(float(samples[j].get('width'))*1116/682-n)<1e-8)
    return v
if __name__=='__main__':
    os.umask(0o077)
    out=Path(sys.argv[1]);b=generate()
    with out.open('xb') as fp:fp.write(b)
    must(out.read_bytes()==b)
