"""Optional comparison after independent replay has finished. Never selects an answer."""
import json,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent
receipt=json.loads((HERE/'receipt.json').read_bytes())
for scope,name in (('repair','recovery'),('challenge','dense')):
    path=R/'weighted'/name/'summary.json'
    blob=path.read_bytes()
    supplied=json.loads(blob)['arms']
    reviewed=receipt[scope]['arms']
    if supplied.keys()!=reviewed.keys():raise ValueError('arms')
    for arm,d in reviewed.items():
        ref=supplied[arm]
        c=d['counts']
        s=ref['distinct']
        for i,j in [('distinct','n'),('terms','final'),('peak_support','peak'),('cumulative_attempted','attempted')]:
            if c[i]!=s[j]:raise ValueError((arm,i))
        for i,j in [('retained','kept'),('refused','HOLD'),('changed','replaced')]:
            if c[i]!=s['action'].get(j,0):raise ValueError((arm,i))
        if not (c['distinct']==ref['matched'] and s['max_changed_upper_ppq']==d['peak_replacement_ppq_and_key'][0] and
                c['physical_records']==ref['all_orders']['n'] and c['accurate_old']==s['original']['PASS'] and
                s['wrong_changes']==s['bad_claims']==s['above_half_percent']==0):raise ValueError((arm,'verdict'))
        if scope=='repair' and (ref['losses']!=c['previously_answered_now_refused'] or
                c['previously_refused']!=ref['previously_refused']['n'] or
                ref['changed_other_deliveries']!=c['prior_delivery_changed']):raise ValueError((arm,'repair'))
    print(name,len(reviewed),hashlib.sha256(blob).hexdigest(),'agrees')
