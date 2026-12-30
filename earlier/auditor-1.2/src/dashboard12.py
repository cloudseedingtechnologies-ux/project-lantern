"""Deterministic, self-contained HTML assembled entirely from local evidence."""
from fractions import Fraction as Q
from decimal import Decimal, localcontext, Context
from html import escape
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[1]
INK='#112a35'
MID='#47606a'
SEA='#006962'
RED='#aa3326'
GOLD='#ffcd70'
BG='#f8f6ee'
LINE='#c4d0cc'


def js(p):
    return json.loads(p.read_bytes())


def svg(w,h,title,items):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<title>{escape(title)}</title>'+''.join(items)+'</svg>')


def txt(x,y,s,size=14,fill=INK,at='middle',weight=500):
    return (f'<text x="{x:.3f}" y="{y:.3f}" font-size="{size}" text-anchor="{at}" '
            f'font-weight="{weight}" fill="{fill}">{escape(str(s))}</text>')


def rect(x,y,w,h,color,r=0):
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{r}" fill="{color}"/>'


def line(x,y,a,b,color=LINE,stroke=1,dashes=''):
    return (f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{a:.3f}" y2="{b:.3f}" '
            f'stroke="{color}" stroke-width="{stroke}" stroke-dasharray="{dashes or "none"}"/>')


def badge(s):
    s=str(s)
    state={'PASS':'pos','YES':'pos','FAIL':'neg','NO':'neg','HOLD':'hold'}.get(s,'dim')
    return f'<span class="{state}">{escape(s)}</span>'


def table(headers,rows):
    return ('<table><thead><tr>'+''.join('<th scope="col">'+escape(h)+'</th>' for h in headers)+
            '</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows)+
            '</tbody></table>')


def witness(native):
    token=next(r for r in native['variants']['original']['rows']
               if r['fixture']=='near65536' and r['mode']=='FP64')
    actual=Q(token['delivered'])
    assert Q(token['target'])==1 and actual==Q(5,4) and token['gate']
    x=lambda v:36+1000*(float(v)-.85)
    white='#fffaf0'
    xx=x(actual)
    obj=[rect(x(.90),134,200,42,'#1e595d',6),line(36,155,486,155,'#bad6d8',1.5),
         txt(35,32,'IDENTICAL VALUES     /     10% LIMIT',14,'#c4e3dd','start',650),
         txt(x(1),86,'1.00',34,white,weight=650),txt(x(1),111,'Exact',16,'#c4e3dd'),
         txt(xx,86,'1.25',34,GOLD,weight=650),txt(xx,111,'Accepted',16,GOLD),
         line(x(1),118,x(1),171,white,1.5),line(xx,118,xx,174,GOLD,1.5),
         f'<circle cx="{x(1)}" cy="155" r="8" fill="{white}"/>',
         f'<path d="M {xx-8} 147 l 16 16 m -16 0 l 16 -16" fill="none" stroke="{GOLD}" stroke-width="5"/>',
         line(x(.9),182,x(1.1),182,'#87d8cc',2),
         txt(x(1),216,'Allowed range',16,'#b1e7df')]
    for t in (.9,1.1):
        obj.extend([line(x(t),133,x(t),186,'#87d8cc',1.4),txt(x(t),206,f'{t:.2f}',16,'#b1e7df')])
    obj.extend([txt(xx,206,'+25%',17,GOLD,weight=700),
         '<g transform="translate(397,7)" stroke="#aecfcf" fill="none" stroke-linecap="round" stroke-width="1.8"><path d="M8 31Q15 35 23 31L23 17L21 6L30 11Q36 10 40 11L48 6L46 19Q48 30 34 32L19 32Q7 32 9 23Q11 19 14 22"/><path d="M29 19h1m8 0h1m-6 4h2"/><path d="M61 4v11m-5-5h10m-3 15h5m-2-3v6" stroke="#ffcd70"/></g>'])
    return svg(520,237,'A 10 percent band around 1 extends from 0.90 to 1.10. The gate accepted 1.25.',obj)


def boundary(native):
    bad=native['two_token']['original']['bad_k']
    assert bad==native['two_token']['isolated_change']['bad_k']==list(range(113,183))
    obj=[]
    for j,k in enumerate(range(106,183)):
        x,y=11+42*(j%11),10+32*(j//11)
        wrong=k in bad
        obj.extend([rect(x,y,38,27,'#fbe1d8' if wrong else '#d8eee7',3),
                    txt(x+19,y+19,k,14,RED if wrong else SEA,weight=600)])
    obj.extend([txt(12,256,'106–112  ·  correct',15,SEA,'start',650),
                txt(466,256,'113–182  ·  25% error',15,RED,'end',650)])
    return svg(477,270,'All 77 tested exponents on the minus side. First wrong exponent 113.',obj)


def trial_plot(archive):
    obj=[]
    for i,c in enumerate(archive['rows']):
        x=8+(i%10)*47
        y=6+(i//10)*42
        correct=c['returned']['result']=='PASS'
        color=SEA if correct else RED
        obj.extend([rect(x,y,43,37,'#dfefe9' if correct else '#f8e0d8',4),
                    txt(x+21.5,y+17,str(i).zfill(2),14,color,weight=700),
                    txt(x+21.5,y+32,('✓' if correct else '×')+(' ✦' if c['offset'] else ''),15,color,weight=700)])
    return svg(482,260,'60 scheduled returns. 38 within tolerance, 22 outside, 9 deliberate offsets.',obj)


def trace(rows):
    obj=[]
    X=lambda t:95+t/3000000*850
    for k in range(7):
        x=X(k*500000)
        obj.extend([line(x,8,x,153),txt(x,176,f'{k/2:g}',16,MID)])
    for k in range(3):
        obj.append(txt(8,42+k*49,f'CPU {k}',16,INK,'start',650))
    for key,q,phase,worker,l,h in rows:
        y=19+int(worker[-1])*49
        x=X(l)
        dx=X(h)-x
        title={'q1.a1.c0':'child 0','q1.a1.c1':'child 1','q1.a2':'q1 join','q2.a2':'retry'}.get(key,q)
        obj.append(f'<g><title>{key} · {l/1000:g}–{h/1000:g} μs</title>')
        obj.append(rect(x,y,dx,31,SEA if phase=='fallback' else INK,3))
        obj.append(txt(x+dx/2,y+21,title,12 if dx<60 else 14,'#ffffff',weight=650))
        obj.append('</g>')
    obj.append(txt(520,202,'Time from window open (ms)',15,MID))
    return '<div class="scroll">'+svg(975,214,'Six queries and ten intervals over three simulated workers and three milliseconds.',obj)+'</div>'


def deadlines(rows):
    obj=[]
    for idx,d in enumerate(rows):
        n=d['correct_on_time']
        y=48+idx*47
        x=87+(n-970)*10
        obj.extend([txt(5,y+6,f'{d["deadline_ms"]} ms',16,INK,'start'),
                    line(87,y,387,y),f'<circle cx="{x}" cy="{y}" r="7" fill="{SEA if n>=990 else RED}"/>',
                    txt(464,y+6,n,17,INK,'end',700)])
    obj.extend([line(287,25,287,211,INK,1.5,'4 4'),txt(287,14,'990 required',14,INK),
                txt(237,257,'Correct deliveries out of 1,000',15,MID)])
    for k in range(970,1001,10):
        obj.append(txt(87+(k-970)*10,230,k,15,MID))
    return svg(478,268,'Counts out of 1,000 at four deadlines. 975, 985, 993 and 997.',obj)


def queue(rows):
    y=lambda v:215-v/6*180
    x=lambda v:46+v*33
    obj=[txt(6,16,'Mean requests in system',14,MID,'start'),
         txt(464,16,'○ Early     ◆ Late',14,INK,'end',600)]
    for k in range(0,7,2):
        obj.extend([line(35,y(k),460,y(k)),txt(18,y(k)+5,k,14,MID)])
    for d in rows:
        a=x(d['seconds'])
        bottom=y(d['early_mean'])
        top=y(d['late_mean'])
        obj.extend([txt(a,234,d['seconds'],14,MID),line(a,bottom,a,top,INK,2),
            f'<circle cx="{a:.3f}" cy="{bottom:.3f}" r="5.5" fill="white" stroke="{INK}" stroke-width="2"/>',
            f'<path d="M {a:.3f} {top-7:.3f} l 7 7 -7 7 -7 -7 Z" fill="{SEA if d["point_screen"]=="PASS" else RED}"/>'])
    obj.append(txt(240,257,'Observation window (s)',15,MID))
    return svg(478,268,'At one second the late mean rises by 0.25 requests. By twelve seconds it rises by nearly three.',obj)



def study_chart(data):
    a=data['by_family']
    obj=[rect(112,7,16,9,SEA),txt(135,16,'Active',14,INK,'start',600),
         rect(227,7,16,9,INK),txt(250,16,'Dense',14,INK,'start',600)]
    for q in range(5):
        x=112+72*q
        obj.extend([line(x,35,x,297,LINE),txt(x,316,f'{q*25}%',13,MID)])
    for index,family in enumerate(('row','cancellation','words','edge','completion','constant')):
        y=42+43*index
        name=dict(words='Word scan',row='Single row',edge='Threshold').get(family,family.capitalize())
        obj.append(txt(3,y+18,name,13,INK,'start',600))
        for offset,route,color in [(0,'active',SEA),(15,'dense',INK)]:
            counts=a[family+'/'+route]
            frac=counts.get('exact_PASS',0)/counts['finite']
            obj.extend([rect(112,y+offset,288*frac,10,color,1),
                        txt(464,y+offset+10,(f'{100*frac:.1f}%' if 0<frac<1 else f'{100*frac:.0f}%'),
                            12,color,'end',650)])
    return svg(470,325,'Exact accuracy per family. Dense passes all single-row and cancellation cases. Both routes pass all constant rows.',obj)


def pretty(s):
    q=Q(s)
    if q==0:
        return '0'
    with localcontext(Context(prec=16)):
        x=Decimal(q.numerator)/q.denominator
        if abs(x)<Decimal('0.001') or abs(x)>=1000000:
            return f'{x:.6e}'
        return f'{float(x):.8g}'


def routing(out):
    options=[]
    store={}
    totals=[]
    for name,label in [('defaults','One page'),('routes','Paired values')]:
        data=js(out/(name+'.json'))
        for which,origin in [('original','Original'),('isolated_change','Divider change')]:
            v=data[which]
            counts=v['counts']
            totals.append([label,origin,len(v['rows']),counts['FALSE ACCEPT'],counts['CORRECT ACCEPT'],counts['DECLINE']])
        for a,b in zip(data['original']['rows'],data['isolated_change']['rows'],strict=True):
            case=a['case']
            spec=data['original']['inputs'][case]
            assert (a['case'],a['mode'])==(b['case'],b['mode'])
            fall=a.get('fallback',a.get('selective'))
            assert fall==b.get('fallback',b.get('selective'))
            if name=='defaults':
                n=132
                lo,hi=spec['target_interval']
                target=pretty(lo) if lo==hi else '≈ '+pretty(lo)
                if 'gap' in spec:
                    note='Gap '+spec['gap']+'. '
                    if case=='true_zero':
                        note+='All values vanish. The vector is correct even though the first weight interval excludes the true weight.'
                    elif spec['first_weight_interval']=='FAIL':
                        note+='The true weight is positive. Its reported center and radius both vanish. Returning zero gives 100% relative error.'
                    else:
                        note+='The first weight interval contains the independent enclosure. A refusal makes no accuracy claim.'
                else:
                    shift=int(spec['shift'])
                    tag=('2^'+str(shift.bit_length()-1)) if shift else '0'
                    note='Common logit shift '+tag+'. The normalized average of identical rows is always the common row.'
            else:
                n=spec['tokens']
                target=pretty(spec['signal'])
                note=('The first two keys agree. Their opposite second coordinates cancel exactly.' if spec['amplitude']!='0'
                      else 'All value rows agree. The output target is the same for every normalized distribution of weights.')
            key=f"{case}/{a['mode']}/{int(fall)}"
            if a['mode']=='FP64' and fall:
                options.append(f'<option value="{case}">{label} · {case.replace("_"," ")}</option>')
            def measure(r):
                if not r['reported_ok']:
                    return dict(p='Declined',x='—',b='—',a='—',v='—')
                covers=r.get('ceiling_contains_error',r.get('pre_check')=='PASS')
                return dict(p={'fast':'Fast','tier1a':'Tier 1A','tier1b':'Tier 1B'}[r['route']],
                            x=pretty(r.get('delivered',r.get('returned_first'))),
                            b=pretty(r['budget'][5] if 'budget' in r else r['total_pre_ceiling']),
                            a='Yes' if covers else 'No',v='Yes' if r['result']=='CORRECT ACCEPT' else 'No')
            assert key not in store
            store[key]=dict(title=f'{n:,} tokens · Expected first component {target}',note=note,items=[measure(a),measure(b)])
    assert len(store)==180 and len(options)==30
    return { 'FIXTURES':''.join(options),'ROUTEJSON':json.dumps(store,sort_keys=True,separators=(',',':')).replace('<','\\u003c'),
             'ROUTETOTALS':table(('Grid','Build','Calls','Wrong accepts','Correct accepts','Refused'),totals)}


def render(out,examples):
    report=ROOT/'report'
    summary=js(out/'summary.json')
    archive=js(out/'archive32.json')
    refs=js(out/'references.json')['historical_and_native']
    native=js(out/'w142.json')
    timing=js(out/'timing.json')
    clean=js(examples/'clean/result.json')
    spans=js(examples/'clean/submission/observer.json')['timing']['spans']
    d={'STYLE':(report/'theme.css').read_text(),'APP':(report/'inspector.js').read_text()}
    d['COUNT']=str(summary['matched'])
    d.update(routing(out))
    study=js(out/'arithmetic.json')
    d['STUDYPLOT']=study_chart(study)
    t=study['counts']
    same_bad=t['fp_match_inaccurate']
    same_good=t['bit_model_PASS']-same_bad
    d['CROSS']=table(('Calculation','Within 10%','Outside 10%','Finite'),[
        ['Bits match',f'{same_good:,}',f'{same_bad:,}',f'{t["bit_model_PASS"]:,}'],
        ['Bits differ',f'{t["exact_PASS"]-same_good:,}',f'{t["exact_FAIL"]-same_bad:,}',f'{t["bit_model_FAIL"]:,}'],
        ['Total',f'{t["exact_PASS"]:,}',f'{t["exact_FAIL"]:,}',f'{t["finite"]:,}']])
    d['FAMILIES']=table(('Family / route','Finite','Nonfinite','Within 10%','Bits match, inaccurate','Accurate, label changed'),
        ([name.replace('/',' / ').capitalize(),*[f'{row.get(k,0):,}' for k in
         ('finite','rejected_nonfinite','exact_PASS','fp_match_inaccurate','accurate_label_changed')]]
         for name,row in study['by_family'].items()))
    d['WITNESS']=witness(native)
    d['GAP']=boundary(native)
    first,second=(native['variants'][x] for x in ('original','isolated_change'))
    d['NATIVE']=table(('42 cases each','Original','Divider change'),[
        ['Wrong at scale 1',first['unit_scale_wrong'],second['unit_scale_wrong']],
        ['Wrong at scale 0.1',first['contract_conditional_wrong'],second['contract_conditional_wrong']],
        ['Correct acceptance',first['counts']['CORRECT ACCEPT'],second['counts']['CORRECT ACCEPT']],
        ['Declined',first['counts']['DECLINE'],second['counts']['DECLINE']]])
    native_table=[]
    for a,b in zip(first['rows'],second['rows'],strict=True):
        def value(r):
            return f'{float(Q(r["delivered"])):.9g}'
        def state(r):
            return badge({'FALSE ACCEPT':'FAIL','CORRECT ACCEPT':'PASS','DECLINE':'HOLD'}[r['observation']]) if r['gate'] else 'Decline'
        native_table.append([a['fixture'],a['tokens'],a['mode'],a['target'],value(a),state(a),value(b),state(b)])
    d['NATIVEALL']=table(('Case','Tokens','Mode','Target','Original','Gate result','Change','Gate result'),native_table)
    selected={item['id'].split('.',2)[-1]:item for item in refs if item['v11_recorded'] is not None}
    assert len(selected)==12 and 'q1.conflict.none' in selected
    d['INITIAL']='q1   /   error² = '+selected['q1.conflict.none']['actual']['error2']
    d['JSON']=json.dumps(selected,sort_keys=True,separators=(',',':')).replace('<','\\u003c')
    d['REFS']=table(('Head','Kind','Reference','Proof','v1.1','v1.2','Acceptance'),
        ([r['head'],r['proof_kind'],'['+', '.join(r['reference'])+']','Present' if r['proof_present'] else 'Absent',
          badge(r['v11_recorded']),badge(r['actual']['certificate']),badge('YES' if r['actual']['accepted'] else 'NO')]
         for r in selected.values()))
    d['TRIALS']=trial_plot(archive)
    cases=archive['rows']
    d['CLASS']=table(('Vector','Same label','Changed label','Total'),[
        (label,*[sum(r['returned']['result']==outcome and r['label_match']==m for r in cases) for m in (True,False)],
         sum(r['returned']['result']==outcome for r in cases)) for label,outcome in [('Within 10%','PASS'),('Above 10%','FAIL')]])
    d['TRIALTABLE']=table(('ID','Base','Offset applied','Observed','True label','Return label','Match'),
        ([r['trial'],badge(r['base']['result']),'Yes' if r['offset'] else 'No',badge(r['returned']['result']),
          r['target_label'],r['returned']['label'],'Yes' if r['label_match'] else 'No'] for r in cases))
    d['WORK']=trace(spans)
    d['DEADLINES']=deadlines(timing['plots']['deadlines'])
    d['QUEUE']=queue(timing['plots']['growth'])
    d['METERS']=table(('Meter','Value','Limit'),
        ([k.replace('_',' '),f'{v:,}',f'{clean["time"]["limits"][k]:,}'] for k,v in clean['time']['meter_totals'].items()))
    order=['transfer','registration','agreement','numerical','certificate','lineage','resources','deadline','sustainable','downstream']
    aliases={'lineage':'Fallback and retry records','deadline':'Correct by deadline','sustainable':'Sustainable throughput',
             'numerical':'Numerical accuracy','agreement':'Observer agreement','downstream':'Downstream labels'}
    d['GATES']=table(('Decision','Clean example'),[(aliases.get(k,k.capitalize()),badge(clean['verdicts'][k])) for k in order])
    labels={'anchors':'Astra controls and native pairs','head_and_time':'Numerics and timing','finite':'Finite completions',
            'routed':'Archived simulator regressions','routed_format':'Simulator record validation',
            'file_recovery':'Custody and recovery','bad_captures':'Invalid capture records',
            'independent_integer':'Independent integer oracle','archived_fp32':'Archived binary32 arithmetic',
            'work_graph':'Work records','linkage':'Cross-checks','time':'Timing','original_controls_new_receiver':'v1.1 controls on v1.2'}
    d['CONTROLS']=table(('Group','Matched','Expected'),[(labels[k],v['matched'],v['total']) for k,v in summary['counts'].items()])
    d['CASES']='<ul>'+''.join(f'<li><a href="examples/{k}/result.json">{k.replace("-"," ").capitalize()} receipt</a></li>'
                             for k in ['clean',*summary['other_examples']])+'</ul>'
    return re.sub('@([A-Z]+)@',lambda m:d[m[1]],(report/'page.html').read_text())

