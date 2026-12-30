"""Explicit receipt map. Each experiment runs in a clean CPython process."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent
ROOT=D.parent
BASE='pa0 pa1 pa2 orbit ext controls main angles radial reserve'.split()
P14=BASE+['fog','arcs','sky','valley']
P15=P14+['breakwater']
LOCKS='horizon10 meridian11 meridian12 horizon13 after13 harbor15'.split()
CHECKS='horizon10/pin meridian11/pin meridian12/lock12 horizon13/lock13 after13/lock14 harbor15/lock15'.split()
PEERS=('horizon_audit/deliver dense_design/deliver reuse_plan/deliver radial_audit/deliver radial_audit/parallel '
       'dense_accuracy/deliver homogeneous_audit homogeneous_audit/medium ripple_audit cell_lemma/deliver '
       'rapid_audit/deliver beam_pressure/deliver sky_referee stripe_study/deliver crest_audit tide_audit '
       'orbit_split/deliver budget480/deliver far_hold/deliver direction_draw/deliver scoped_roll/deliver '
       'radial_hold/deliver dense_blind/deliver arc_blind/deliver summit_blind/deliver valley_blind/deliver '
       'breakwater_blind/deliver').split()
ROLLS={'pa0':'oarc0','pa1':'oarc1','pa2':'oarc2','orbit':'ofresh','ext':'oext','controls':'controls'}
def sources():
    z=json.loads((ROOT/'horizon10/draw.json').read_bytes())
    out={'hreference':'far_hold/deliver/verify.py --seed '+z['main'],
         'hwire':'far_hold/deliver/wire.py --seed '+z['main'],
         'hannotated':'direction_draw/deliver/verify.py --seed '+z['direction']}
    for k in ['radial','reserve']:out['pre'+k]='delivery10/new_panel.py '+k
    for k in ['fog','arcs']:out['pre'+k]='delivery10/blind12.py '+k
    out.update(presky='delivery10/summit.py',prevalley='after13/valley.py',prebreakwater='harbor15/challenge.py')
    return out
def stages(k):
    f='f'+k;s='s'+(k[-1] if k.startswith('pa')else k)
    m='marc'if k=='controls'else 'mt'+k+('b'if k in ('radial','reserve')else'')
    if k in ROLLS:cmd='horizon_fix/grade.py '+ROLLS[k]+' work/'+f
    elif k=='main':cmd='horizon_fix/panel.py main work/fmain logs/hreference.out logs/hwire.out'
    elif k=='angles':cmd='horizon_fix/panel.py direction work/fangles logs/hannotated.out'
    else:cmd=sources()['pre'+k]+' work/'+f
    out={f:cmd,s:f'delivery10/frozen.py work/{f} work/{s}',
           m:f'delivery10/address.py work/{f} work/{m}',
           'z'+k:f'meridian12/measure.py work/{f} work/z{k}'}
    for prefix,which in [('b','trial'),('q','shorecheck'),('rv','ripplecheck')]:
        out[prefix+k]=f'horizon13/{which}.py work/{f} work/z{k} work/{prefix}{k}'
    for prefix,which in [('y','grade14'),('td','tidetest'),('ha','harborcheck')]:
        out[prefix+k]=f'after13/{which}.py work/{f} work/z{k} work/q{k} work/rv{k} work/{prefix}{k}'
    if k in ('sky','valley'):out['ye'+k]=out['y'+k].replace(' work/y'+k,' work/ye'+k)+' eager'
    return out
def ref(*keys):return 'delivery10/refcheck.py '+' '.join('work/f'+k for k in keys)
def bulk(keys):return 'delivery10/bulk_check.py '+' '.join('work/f'+k+' work/z'+k for k in keys)
def turbo(keys):return 'delivery10/turbocheck.py '+' '.join('work/f'+k+' work/q'+k+' work/rv'+k for k in keys)
def controls():
    a={'grid10':'horizon10/grid.py','form10':'delivery10/moments.py',
       'pressure':'delivery10/pressure.py','prefixes':'delivery10/prefixes.py work','lines2':'delivery10/lines.py work/fcontrols',
       'rt0':ref('pa0','pa1','pa2'),'rt1':ref('angles','controls','orbit','ext'),'rt2':ref('main'),
       'txradial':ref('radial'),'txreserve':ref('reserve'),'gate3':'delivery10/gates.py '+' '.join('work/f'+k for k in BASE),
       'align13':'delivery10/align.py work/farcs logs/prearcs.out work/fsky logs/presky.out',
       'valign':'after13/valign.py work/fvalley logs/prevalley.out',
       'rapidmain':bulk(['main']),'rapidaux':bulk([k for k in BASE if k!='main']),
       'crossfast':'rapid_audit/deliver/verify.py','crosscell':'cell_lemma/deliver/audit.py',
       'tight13':'delivery10/pressure13.py','rpctrl':'delivery10/ripplepressure.py',
       'drfull':'dense_accuracy/deliver/replay.py --main work/hmain --angles work/hangles --history work/fpa0 work/fpa1 work/fpa2',
       'clocksummary':'delivery10/clock_table.py work/fmain work/zmain logs/clocks12.out logs/rapidtime.out',
       'clock13report':'delivery10/clock_table.py work/fmain work/zmain logs/clocks13.out',
       'stripe_verify':'stripe_study/deliver/verify.py','crest01':'after13/attest.py work',
       'diag14':'after13/diagonal.py work','tctrl':'after13/controls.py .',
       'abox':'after13/contact_check.py anchors','allcert14':'after13/contact_check.py work',
       'hide':'harbor15/nohelper.py work','newcert':'after13/contact_check.py work breakwater'}
    for k in ['fog','arcs','sky','valley','breakwater']:
        a['rt'+k]=ref(k);a['bulk'+k]=bulk([k]);a['gate'+k]='delivery10/gates.py work/f'+k
        if k not in ('valley','breakwater'):
            for m,src in [('pair','paired_trial'),('line','line')]:a[m+k]='dense_accuracy/deliver/'+src+'.py work/f'+k
    for key,sets in zip('abcdef',[['arcs','reserve','main','radial'],['angles','controls','ext','orbit','fog'],
              ['pa0','pa1','pa2'],['sky'],['valley'],['breakwater']],strict=True):
        a['turbo13'+key]=turbo(sets)
    return a
def claims():
    # Output JSON names are relative to each subprocess's explicitly specified working directory.
    jobs=[]
    def add(folder,example,script,before='',wd='.'):
        jobs.append((example,script,wd,before or str(Path(folder)/(example+'.json'))))
    h='horizon_audit/deliver'
    for k,name in [('audit','receipt'),('dual','dual'),('tensor_audit','tensor'),('reserve','reserve')]:
        add(h,'horizon_'+k,k+'.py',name+'.json',h)
    d='dense_design/deliver'
    for k,name,file in [('startup','startup','startup'),('verify','mirror','mirror-controls'),('live_check','live','live-controls')]:
        add(d,'dense_'+name,k+'.py',file+'.json',d)
        if k!='startup':add(d,'history_'+name,k+'.py --records ../../prior10/records',name+'-history.json',d)
    r='radial_audit/deliver'
    for name,arg in [('audit','work/fangles work/fcontrols work/fmain'),('controls','work/fcontrols'),('stress','work/fcontrols')]:
        add(r,'radial_'+name,r+'/'+name+'.py '+arg,r+'/'+name+'.json')
    add('radial_audit/parallel','parallel','radial_audit/parallel/check.py work/fcontrols','radial_audit/parallel/check.json')
    for k,script in [('homogeneous_audit','audit.py ..'),('homogeneous_audit/medium','audit_medium.py ../..'),
                     ('ripple_audit','audit.py ..'),('ripple_audit','scratch.py ..'),
                     ('crest_audit','audit.py ..'),('tide_audit','audit.py ..')]:
        name='scratch' if script.startswith('scratch')else 'receipt'
        add(k,k.replace('/','_')+'_'+name,script,name+'.json',k)
    add('sky_referee','referee','sky_referee/verify.py work/fsky work/zsky work/qsky work/rvsky','sky_referee/receipt.json')
    return jobs
def tables():
    return {'tab14':'delivery10/tables.py work work/tab14 '+' '.join(P14),
            'survey14':'after13/survey.py work work/survey14','complete14':'after13/complete.py work work/complete14',
            'tab15':'delivery10/tables.py work work/tab15 '+' '.join(P15),
            'board':'harbor15/board.py work work/board'}
if __name__=='__main__':
    print(json.dumps(dict(input_checks=sources(),panels={k:stages(k)for k in P15},
        comparisons=controls(),audit=claims(),tables=tables()),indent=2,sort_keys=True))
