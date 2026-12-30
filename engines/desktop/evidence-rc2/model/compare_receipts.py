"""Compare only claims exposed by producer receipts. No missing call becomes a refusal."""
from collections import Counter,defaultdict
from fractions import Fraction as F
import json,math,re
from admission import MODES,PREC,need,sha,packed,word,put,tabular,report,line,A4,A5,A8,AUD,ADD,D
from arithmetic import rn
from dyadic import accurate,covered,box

def record(data,a):
    raw=data[a+AUD]
    expected=('62bc98a784269d6aa5580c469ccb321980c6947ad437f353098a0fcd66af80d3' if a==A4 else
              'c8216230a44db76ad63f015e4bff6df13ef3acc21edf5ae16962fc633d53f3e5')
    need(sha(raw)==expected,'embedded receipt pin')
    return json.loads(raw)
def num(x):
    need(type(x) in (int,float) and math.isfinite(x),'expected finite recorded binary64')
    return F(x)
def keycheck(x,cases,query=False):
    i=x['fixture_index'];c=cases[i]
    for k in (['stored_sha256','wire_sha256']+(['query_sha256'] if query else [])):
        need(x[k]==c[k],'mismatched producer identity')
    return i,c

def join(data,cases,E,families,ledger,out):
    table=[];summary={};partial={};foc={};caveats=[]
    bykey={(int(a['index']),a['format'],int(a['fallback'])):a for a in ledger}
    for a,tag in [(A4,'B4_checkpoint9'),(A5,'B5_top_level')]:
        b5=a==A5
        x=record(data,a)
        need(x['external_independent_observer_capture']=='MISSING_PENDING_EXTERNAL_CUSTODY','custody changed')
        need(x['public_store_parity_vs_wire']=={'EXACT_MATCH_ALL_FIELDS':3708},'producer parity labels')
        fm={tuple(s['indices']):s['all_permutations_identical_delivery'] for s in x['permutation_families_summary']}
        need(set(fm)==set(families) and len(fm)==len(x['permutation_families_summary']),'permutation family sets')
        if b5:need(fm==families,'family flags')
        rows=partial[tag]={};tot=Counter();foc[tag]={}
        def add(i,fmt,fb,name,fields):
            key=(i,fmt,fb)
            r=rows.setdefault(key,dict(source=tag,index=i,stored=cases[i]['stored_sha256'],
                              mode=fmt,fb=fb,fragments=[],native='HOLD'))
            need(name not in r['fragments'],'duplicate summary key')
            for j,y in fields.items():
                need(j not in r or r[j]==y,'overlapping fragments disagree '+str((key,j,r.get(j),y)))
                r[j]=y
            r['fragments'].append(name)
        for ix,v in x['focus_fixtures'].items():
            i,c=keycheck(v,cases,True);need(str(i)==ix,'index')
            m=c['gaps'].count(0);ax=c['axis']
            need(ax==0 and v['finite'] and v['all_v_zero']==(not any(c['values'])),'support')
            need(int(v['D_lo_u192_hex'],16)==m*D and int(v['D_hi_u192_hex'],16)==m*D+132-m,'U192 enclosure')
            need(set(v['modes'])=={f+'_fb'+str(b) for f in MODES for b in (0,1)},'focus settings')
            t=E[i];L,H=t['lo'],t['hi']
            for setting,d in sorted(v['modes'].items()):
                mode,toggle=setting.split('_fb');fb=int(toggle);ok=d['ok'];p=PREC[mode]
                src=t['sequential'];calc=src['by_mode'][mode]
                fields={'ok':ok,'engine':d['route'],'raw_status':d['raw_status'],'proof_id':d['proof_id'],
                        'z0':None,'h0':None,'digest':d['z_sha256']}
                for k in ('b_out','b_pre','b_tot'):
                    fields[k]=word(num(d[k]));need(num(d[k])>=0,'negative budget')
                need((ok,d['raw_status'],d['route']) in [(True,0,'fast'),(True,2,'tier1b_refined'),(False,3,'refused')],'summary status')
                if ok:
                    need(re.fullmatch('[0-9a-f]{64}',d['proof_id']),'digest text')
                    h=num(d['h0']);z=num(d['z0'])
                    fields.update(z0=word(z),h0=word(h))
                    need(rn(z,p)==z and sha(packed(z,ax))==d['z_sha256'],'single supporting coordinate and zeros vs digest')
                    need(accurate(z,L,H) and covered(z,num(d['b_tot']),L,H),'conditional sparse result')
                    need(covered(h,num(d['b_pre']),L,H) and abs(h-z)<=num(d['b_out']),'scalar pre and output')
                    need(num(d['b_tot'])>=num(d['b_out'])+num(d['b_pre']),'scalar sum')
                    fields['support_check']='scalar and 63 positive zeros match final digest, exact target inequality passes'
                    tot['sparse_final_digest_matches']+=1
                else:
                    need(d['z0'] is None and d['h0'] is None and d['z_sha256'] is None,'refusal')
                    fields['support_check']='reported refusal'
                if b5:
                    need(ok==calc['ok'],'focus fast accept')
                    if ok:
                        need(d['z_sha256']==calc['sha'] and z==calc['z'] and h==src['h'],'model vs focus')
                        need((num(d['b_out']),num(d['b_tot']),num(d['b_pre']))==(calc['out'],calc['total'],src['pre']),'focus budgets')
                        tot['fast_delivered_focus_budget_triplets_matched']+=1
                tot['focus_settings']+=1;tot['focus_returns']+=ok
                add(i,mode,fb,'focus',fields);foc[tag][i,mode,fb]=d
        for v in x['post_freeze_fp64_fb0_inventory_blind618']:
            i,c=keycheck(v,cases)
            need(F(v['matched_gaps'][0])==max(c['gaps']) and
                 {num(u) for u in v['v_magnitudes']}=={abs(t) for t in c['values'] if t},'tail input')
            t=E[i];pred=t['sequential'];d=pred['by_mode']['FP64']
            for b in (0,1):
                pref='fp64_fb'+str(b)+'_';ok=v[pref+'ok'];val=v[pref+'z0']
                fields={'ok':ok,'engine':v[pref+'route'],'z0':word(num(val)) if ok else None}
                need((val is not None)==ok,'status')
                if b5:
                    need(ok==d['ok'] and (not ok or num(val)==(d['z'] if c['axis']==0 else 0)),'inventory predicted status/axis')
                if not b:
                    digest=v[pref+'z_sha256'];bw=num(v[pref+'b_weight_hi']);pre=num(v[pref+'b_total_pre_hi']);total=num(v[pref+'b_total_deliv_hi'])
                    fields.update(digest=digest,raw_status=v[pref+'raw_status'],b_weight=word(bw),b_pre=word(pre),b_tot=word(total))
                    if b5:
                        need((bw,pre,total)==(pred['bw'],pred['pre'],d['total']),'inventory budgets')
                        if ok:
                            need(digest==d['sha'] and accurate(d['z'],t['lo'],t['hi']),'tail digest or accuracy')
                            fields['inventory_check']='model final digest matches'
                            tot['inventory_prediction_digest_matches']+=1
                        tot['inventory_budget_triplets_matched']+=1
                    if not ok:need(digest is None,'refusal digest')
                add(i,'FP64',b,'FP64_72',fields)
        if not b5:
            inv=json.loads(data[A4+'post_freeze_fp64_fb0_inventory.json'])
            for v in inv['blind_618_nonzero_v_tail_fixtures']:
                i,c=keycheck(v,cases)
                need(c['gaps'].count(0)==131 and any(c['values']),'tail scope')
                for b in (0,1):
                    pref='fp64_fb'+str(b)+'_';ok=v[pref+'ok']
                    d={'ok':ok,'engine':v[pref+'route']}
                    if b:d['z0']=word(num(v[pref+'z0'])) if ok else None
                    else:d.update(raw_status=v[pref+'raw_status'],b_weight=word(num(v[pref+'b_weight_hi'])),b_pre=word(num(v[pref+'b_total_pre_hi'])))
                    add(i,'FP64',b,'FP64_216',d)
        for key,row in rows.items():
            i,fmt,fb=key
            need(not row['ok'] or box(E[i]['lo'],E[i]['hi'],PREC[fmt])[3],'infeasible reported acceptance')
            row['rc1']=bykey[key]['outcome'];row['fragments']='|'.join(row['fragments'])
            row['transition_if_claim_true']=row['rc1']+('A' if row['ok'] else 'R')
            tot['reported_returns' if row['ok'] else 'reported_refusals']+=1
            tot['distinct_status_keys']+=1
            if row.get('digest'):tot['unique_final_digest_keys']+=1
            if row.get('digest') and b5:
                need(E[i]['sequential']['by_mode'][fmt]['sha']==row['digest'],'published SHA')
                tot['independent_digest_agreements']+=1
            if row.get('digest') and bykey[key]['rc1_full_pass_status']=='PASS':tot['historically_full_with_published_digest']+=1
            table.append(row)
        bysetting={}
        for f in MODES:
            for fb in (0,1):
                k=f+'_fb'+str(fb)
                u=x['wire_by_mode_fb'][k];deliver=sum(n for t,n in u.items() if t.startswith('CA_'))
                limit=sum(1 for t in ledger if t['format']==f and int(t['fallback'])==fb and t['feasible']=='PASS')
                need(deliver+u['REFUSED']==618 and deliver<=limit,'mode accounting')
                if b5:need(deliver==limit and u['CA_fast']==limit,'saturation')
                bysetting[k]=dict(producer_reported_accurate=deliver,independent_format_limit=limit,producer_reported_refused=u['REFUSED'])
        tot['distinct_final_digest_values']=len({r['digest'] for r in rows.values() if r.get('digest')})
        summary[tag]=dict(available=dict(tot),modes=bysetting,
            reported_store_parity=x['public_store_parity_vs_wire'],reported_wire=x['wire_stats'],
            permutations_equal_reported=sum(fm.values()),permutation_class_memberships_verified=len(fm),
            disclosure='Receipt fragments only. Count and digest agreement confers zero native or external-observer credit.')
    prev,new=partial.values()
    shared=set(prev)&set(new)
    change=Counter();details=[]
    for k in sorted(shared):
        a,b=prev[k],new[k]
        t=('D' if a['ok'] else 'R')+('D' if b['ok'] else 'R')
        change[t]+=1
        if t=='DD' and a.get('digest') and b.get('digest'):
            change['both_digest_same' if a['digest']==b['digest'] else 'both_digest_changed']+=1
        details.append(dict(index=k[0],mode=k[1],fallback=k[2],states=t,from_path=a['engine'],to_path=b['engine']))
    # An explicitly historical table is carried into the newer top-level receipt.
    prior=[record(data,k)['post_freeze_fp64_fb0_inventory_prior180'] for k in [A4,A5]]
    need(prior[0]==prior[1] and len(prior[0])==8,'historical carryover changed')
    summary['historical_8_prior180_rows_unchanged']=sorted(x['case'] for x in prior[0])
    cross={};implied={}
    for setting in summary['B4_checkpoint9']['modes']:
        fmt,sw=setting.split('_fb')
        ar=Counter(r['states'] for r in details if r['mode']==fmt and r['fallback']==int(sw))
        cross[setting]={k:ar[k] for k in ('DD','DR','RD','RR')}
        x,y=[summary[t]['modes'][setting] for t in ('B4_checkpoint9','B5_top_level')]
        p,q=x['producer_reported_accurate'],y['producer_reported_accurate']
        need(p<=q==y['independent_format_limit'],'saturation relation')
        implied[setting]={'DD':p,'DR':0,'RD':q-p,'RR':618-q}
        need(all(ar[k]<=v for k,v in implied[setting].items()),'inconsistent conditional subset')
    summary['conditional_B4_to_B5']={'by_setting':implied,
        'condition':'Only if claims are complete and correct, every delivery accurate and both runs span the exact same grid. No raw observation credit.'}
    summary['shared_status_fragments']={'n':len(shared),'producer_label_transitions':dict(change),'actual_by_setting':cross,
        'scope':'D reported delivery, R reported refusal. WIRE fragments only. Full raw and independently observed joins remain HOLD.'}
    summary['native']={'build4_requested_archive':False,'complete_observed_wire':0,'complete_observed_public_store':0,
            'native_applicable_proofs_checked':0,'independent_observer':False,'paired_route_verdict':'HOLD'}
    put(out/'receipt-fragments.jsonl',b''.join(map(line,table)))
    put(out/'fragment-transitions.csv',tabular(details,list(details[0])))
    report(out/'receipt-review.json',summary)
    return summary
