"""Instrument only our own finite-grid rational calculations. Never load a candidate."""
from collections import Counter,defaultdict
from fractions import Fraction as F
from admission import MODES,PREC,need,sha,packed,word,put,tabular,report,line
from arithmetic import power
from dyadic import box,accurate,covered,body,returned
from enclose import LL,LU,truth_interval,verify_weight

def reduce(cases,groups,ledger,out):
    estimates={};classes={};truth=[];keys=[]
    totals=Counter();order=Counter();gates=Counter()
    switches=defaultdict(Counter);alts=Counter()
    for i,r in cases.items():
        g,v,ax=r['gaps'],r['values'],r['axis']
        m=g.count(0);target=truth_interval(g,v)
        tlo,thi=map(F,r['ref']['target'][:2])
        need(tlo<=thi and max(tlo,target[0])<=min(thi,target[1]),'hulls disagree')
        # Use the union, a conservative outer interval for BOTH reference calculations.
        l,h=min(tlo,target[0]),max(thi,target[1])
        truth.append(dict(index=i,axis=ax,lower=str(target[0]),upper=str(target[1]),stored=r['stored_sha256']))
        ti=estimates[i]=dict(lo=l,hi=h)
        for tag,new in [('sequential',False),('grouped',True)]:
            y,bw,arith,pre,L,H,count=body(g,v,new)
            need(covered(y,pre,l,h),'pre-output inequality')
            wkeys=[]
            for q,n in sorted(Counter(g).items()):
                boxrow=verify_weight(q,m,L,H)
                ref=sha(line(boxrow))
                need(classes.setdefault(ref,boxrow)==boxrow,'bracket collision')
                wkeys.append([str(q),n,ref])
            need(sum(j[1] for j in wkeys)==132,'all token weights')
            ti[tag]=state=dict(h=y,bw=bw,bar=arith,pre=pre,L=L,H=H,n=count,by_mode={},weight_keys=wkeys)
            for j,mode in enumerate(MODES):
                p=PREC[mode];z,bo,tot,passed=returned(y,pre,p,not any(v))
                _,_,witness,feasible=box(l,h,p)
                witness=witness if h>=0 else -witness
                if feasible:need(accurate(witness,l,h),'format witness')
                need(feasible==passed and accurate(z,l,h)==passed,'gap between feasibility and acceptance')
                need(covered(z,tot,l,h) and bo>=abs(z-y) and tot>=bo+pre,'delivered and charge checks')
                # OFF is only the fast acceptance. ON resolution of impossible rows
                # is a prediction conditional on a sound gate for the later refinement.
                state['by_mode'][mode]=dict(z=z,out=bo,total=tot,ok=passed,witness=witness if feasible else None,
                    sha=sha(packed(z,ax)) if passed else None)
                gates[tag+'_'+mode+('_accept' if passed else '_withhold')]+=2
                if tag=='sequential':
                    for k in (0,1):
                        a=ledger[6*i+2*j+k]
                        need((a['feasible']=='PASS')==feasible,'frozen format judgment')
                        outcome='A' if passed else 'R'
                        pair=a['outcome']+outcome
                        switches[mode+('_ON' if k==0 else '_OFF')][pair]+=1
                        totals[pair]+=1
                        keys.append(dict(index=i,stored_sha256=r['stored_sha256'],mode=mode,fallback=1-k,
                            rc1_state=a['outcome'],rc1_full=a['rc1_full_pass_status'],axis=ax,mathematically_attainable=int(feasible),
                            independent_fast_accept=int(passed),nominal_fp64_hex=word(y),
                            hypothetical_final_widened_fp64_hex=word(z) if passed else '',
                            hypothetical_delivered_64_f64le_sha256=state['by_mode'][mode]['sha'] or '',
                            b_weight_hex=word(bw),b_arith_hex=word(arith),b_pre_hex=word(pre),b_output_hex=word(bo),
                            b_total_hex=word(tot),conditional_transition=pair,native_status='HOLD'))
        a,b=ti['sequential'],ti['grouped']
        need(a['L']==b['L'] and b['H']<=a['H'] and b['pre']<=a['pre'],'grouping comparison')
        if m==131:
            need(a==b,'tail model changed')
        else:
            need(b['n']==132-m and b['H']==m*(1+power(-52)),'grouped cases')
            pkey='m%d_%s'%(m,r['ref']['parameters']['layout'])
            o1=(1-abs(a['h']))*(1<<53);o2=(1-abs(b['h']))*(1<<53)
            need(o2 in (2,0) and o2<=o1,'max offset')
            # Require strict comparison against the *true target* on every changed case.
            if a['h']!=b['h']:
                need(max(abs(b['h']-l),abs(b['h']-h))<min(abs(a['h']-l),abs(a['h']-h)) and
                     not (l<=a['h']<=h),'unproven improvement')
            order[(pkey,int(o1),int(o2),word(a['pre']),word(b['pre']))]+=1
        for mode in MODES:
            r1,r2=a['by_mode'][mode],b['by_mode'][mode]
            same=r1['sha']==r2['sha']
            need(r1['ok']==r2['ok'],'changed decision')
            if not same:need(mode=='FP64' and m<=2,'unexpected change')
            alts[mode+('_same' if same else '_improved')]+=2
    series=[];full=[]
    families={};fine=Counter()
    for ids in groups:
        v={}
        for label in ['sequential','grouped']:
            unique={mode:len({estimates[i][label]['by_mode'][mode]['sha'] for i in ids}) for mode in MODES}
            v[label]=unique
        need(v['sequential']['FP64']==(3 if ids[0]%103<64 else 1),'family FP64')
        need(v['sequential']['FP32']==v['sequential']['BF16']==1,'family narrow')
        need(all(x==1 for x in v['grouped'].values()),'new group invariance')
        families[tuple(ids)]=all(x==1 for x in v['sequential'].values())
        fine['sequential_nonidentical']+=int(not families[tuple(ids)])
        fine['grouped_nonidentical']+=int(any(x>1 for x in v['grouped'].values()))
        series.append(dict(indices=ids,**v))
    for i,o in estimates.items():
        e={'index':i,'axis':cases[i]['axis']}
        for tag in ('sequential','grouped'):
            p=o[tag];e[tag]={k:word(p[k]) for k in ('L','H','h','bw','bar','pre')}
            e[tag].update(deferred_terms=p['n'],weight_keys=p['weight_keys'],modes={k:dict(
                would_pass=a['ok'],counterfactual_z_hex=word(a['z']) if a['ok'] else None,
                output_charge=word(a['out']),total_charge=word(a['total']),
                attainable_example=word(a['witness']) if a['ok'] else None)
                for k,a in p['by_mode'].items()})
        full.append(e)
    need(len(keys)==3708 and len(families)==190 and len(truth)==618,'accounting')
    need(sum(gates.values())==7416 and sum(alts.values())==3708,'settings')
    out.mkdir(mode=0o700)
    for name,records in [('rational-targets',truth),('order-families',series),('model-frames',full)]:
        put(out/(name+'.jsonl'),b''.join(map(line,records)))
    put(out/'conditional-grid.csv',tabular(keys,list(keys[0])))
    report(out/'scaled-weights.json',dict(ln2=[str(LL),str(LU)],classes=classes))
    def matrix(cnt):return {u+v:cnt[u+v] for u in 'AWR' for v in 'AWR'}
    data={'scope':'Independent one-axis numerical model. No candidate code or native evidence used. Conditional transitions assume complete and accurate reports.',
       'grid_positions_per_variant':618*132,'weight_classes':len(classes),'target_hulls':len(truth),
       'families':dict(fine),'order_by_layout':[dict(layout=k,sequential_offset=a,grouped_offset=b,
         sequential_pre_hex=c,grouped_pre_hex=d,indices=v) for (k,a,b,c,d),v in sorted(order.items())],
       'conditional_rc1_to_saturated_grid':matrix(totals),
       'conditional_by_setting':{k:matrix(v) for k,v in sorted(switches.items())},
       'counts':dict(gates),'batch_comparison':dict(alts),'native_calls':0,
       'reported_claims_used_to_generate_our_values':False}
    report(out/'prediction.json',data)
    return estimates,families,data
