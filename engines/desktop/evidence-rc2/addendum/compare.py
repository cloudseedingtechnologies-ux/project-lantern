"""Lantern historical addendum. Digest-bound output comparison, CPU data only."""
import csv, io, json, os, sys, struct, zipfile
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from packets import need,sha,frame,inputs,physical,target,accuracy,narrow,evidence,MODES,octets

B5='8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
ADD='925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478'
IMAP='e65b832d708a4fd7dfa10f08e602d8c4caa8673ca2f01896ed6237d69a4cbb4d'
L45='799115f43d01e6288ac5fd783652150d9cfd91b829e1c7adaf9dffdf8b275968'
RC1='bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'
FRAMES='579401056fee3ad4100d21319cb921ab8b6d69ad71da97353766d59e5133b6cf'
INPUTS='9a6023207981bd1b9f50175b7bc84c24fdf1b97f036139feda4575c390dfc156'
CALLS='42f38004516b78d3b04df30a1acb93c80d4e051fdfe072fb4b98dd82c6fc74f2'
PREFIX='.astralis/lantern-v72-closure/'
SETTINGS=[(m,s) for m in MODES for s in (True,False)]

def pin(b,h):
    need(sha(b)==h,'pin mismatch '+h)
    return b
def openzip(path,digest):
    return zipfile.ZipFile(io.BytesIO(pin(path.read_bytes(),digest)))
def digest(raw):
    return sha(raw) if raw is not None else None
def strict(keys):
    d=dict(keys)
    need(len(d)==len(keys),'duplicate property')
    return d
def load(b):
    return json.loads(b,object_pairs_hook=strict)
def lines(b):return [load(x) for x in b.splitlines()]
def key(r):
    need(type(r['fallback']) is bool and r['mode'] in MODES and r['suite'] in ('defaults','router'),'typed key')
    return r['suite'],r['case'],r['mode'],r['fallback']
def keyed(rr):
    d={key(r):r for r in rr}
    need(len(rr)==len(d)==180,'180 unique keys')
    return d
def printjson(r):return (json.dumps(r,sort_keys=True,separators=(',',':'))+'\n').encode()
def save(p,b):
    with p.open('xb') as f:f.write(b)
    need(p.read_bytes()==b,'reread')
def read_observations(old,b5):
    with openzip(b5,B5) as z:
        raw=pin(z.read(PREFIX+'000008/artifacts/comparison_180_build1_vs_feature_e.jsonl'),ADD)
        imap=load(pin(z.read(PREFIX+'000009/artifacts/prior_180_identity_map.json'),IMAP))
    need(imap['prior_180_jsonl_sha256']==ADD,'prior map target')
    add=keyed(lines(raw))
    lineids={key(load(b)):sha(b) for b in raw.splitlines(keepends=True)}
    links=keyed(imap['entries'])
    need(add.keys()==links.keys(),'scope correspondence')
    legacy=old/'legacy-study/evidence'
    ff=lines(pin((legacy/'inputs.jsonl').read_bytes(),INPUTS))
    cc=lines(pin((legacy/'calls.jsonl').read_bytes(),CALLS))
    fs={x['case']:x for x in ff}
    cs={(x['case'],x['mode'],x['selective_fallback']=='on'):x for x in cc}
    need(len(fs)==len(ff)==30 and len(cs)==len(cc)==180,'legacy shape')
    return raw,add,lineids,links,fs,cs

def verify_map(row,link,rec):
    need(key(row)==key(link),'map key')
    for k in ('feature_e_result','feature_e_route','feature_e_output_f64le_sha256','input_wire_sha256'):
        need(row[k]==link[k],'map '+k)
    need(row['transition']==link['transition_vs_archived_407'],'map transition')
    need(rec['expanded_wire_with_query_sha256']==row['input_wire_sha256'],'query plus expanded packets')
    need(rec['framed_wire_sha256']==link['framed_wire_sha256'],'compact packet digest')
    need(rec['suite']==row['suite'] and rec['case']==row['case'],'fixture binding')
    for k,v in (('input_scaled_query_sha256','query_fp32_sha256'),('input_cold_page_sha256','cold_page_sha256')):
        need(row[k]==(rec[v] if rec['suite']=='router' else None),'router commitment '+k)
    need(link['matching_blind_618_fixture_indices_by_wire_sha256']==rec['cross_domain_hits'],'map wire slot')
    need(link['matching_blind_618_fixture_indices_by_framed_wire_sha256']==rec['matching_indices'],'map framed slot')

def vector(r,prefix):
    route=r[prefix+'_route']
    x=r[prefix+'_delivered_vec64']
    h=r[prefix+'_output_f64le_sha256']
    w=r[prefix+'_delivered_vec64_hex']
    result=r[prefix+'_result']
    if result=='DECLINE':
        need(route=='refused' and x is h is w is None,'refusal fields')
        return None
    need(route in ('fast','tier1b') and (r['fallback'] or route=='fast'),'route')
    need(type(x) is list and len(x)==64 and all(type(y) is float for y in x),'all 64 doubles')
    v=octets(w,512)
    need(sha(v)==h and struct.pack('<64d',*x)==v,'vector binding')
    narrow(v,r['mode'])
    return v

def summarize(z,mode,iv):
    a=accuracy(z,iv)
    need(a in ('A','W','R'),'inconclusive accuracy')
    if a=='R':return dict(state=a)
    b=narrow(z,mode)
    return dict(state=a,widened_sha256=sha(z),requested_sha256=sha(b),first='0x'+b[:len(b)//64][::-1].hex())
def nearest(x,mode):
    # All legacy targets are non-negative, finite, <= 1 and supported only on axis 0.
    need(0<=x<=1,'target domain')
    if not x:return bytes(512)
    p,e_min={'FP64':(53,-1022),'FP32':(24,-126),'BF16':(8,-126)}[mode]
    e=x.numerator.bit_length()-x.denominator.bit_length()
    e-=int(x<F(2)**e)
    step=F(2)**(max(e,e_min)+1-p)
    q,rem=divmod(x,step)
    q+=int(2*rem>step or 2*rem==step and q%2)
    z=q*step
    need(F(float(z))==z,'exact encoding')
    return struct.pack('<d',float(z))+bytes(504)

def old_transcripts(z,suite):
    name='original' if suite=='defaults' else 'original_router'
    blobs=[z.read('payload/'+a+'.txt') for a in ('inputs/cross/'+name,'inputs/cross/guard_'+suite,
                                                            'results/O0/'+suite,'results/O3/'+suite)]
    need(blobs[2]==blobs[3],'Lantern45 O0 and O3 disagree')
    masks=[[r for r in b.splitlines(keepends=True) if r.startswith((b'I ',b'P '))] for b in blobs]
    need(all(v==masks[-1] for v in masks),'four physical streams differ')
    orig,old=inputs(blobs[0]),inputs(blobs[-1])
    need(orig.keys()==old.keys(),'historical names')
    return orig,old,[sha(x) for x in blobs]

def compare_one(r,orig,old,saved,iv):
    m=r['mode']
    b1,fe=vector(r,'build1_407'),vector(r,'feature_e')
    base=old['final']
    need(b1==orig['final'] and r['build1_407_route']==orig['route'],'original 407')
    need(saved['return_record_sha256']==old['sha'] and saved['route'].lower()==old['route'],'Lantern45 ledger')
    need(digest(base)==saved.get('final_widened_f64le_sha256'),'Lantern45 final vector')
    outs=[summarize(v,m,iv) for v in (b1,base,fe)]
    b,l,c=[v['state'] for v in outs]
    need(l==('A' if saved['accuracy']=='PASS' else 'R'),'Lantern45 label')
    labels={'A':'CORRECT ACCEPT','R':'DECLINE','W':'FALSE ACCEPT'}
    need([r['build1_407_result'],r['feature_e_result']]==[labels[b],labels[c]],'score contradicts label')
    byte_same=b1 is not None and b1==fe
    need(r['byte_identical_whole_vector'] is byte_same,'claimed vector equality')
    transition={'AA':'kept_accurate_byte_identical','WA':'wrong_to_corrected','WR':'wrong_to_refusal',
                'RR':'refusal_remained','RA':'refusal_to_corrected'}.get(b+c)
    need(r['transition']==transition and ((b+c=='AA')==byte_same),'reported transition')
    outs[0].update(route=orig['route'],charges=evidence(orig,iv),raw_sha256=orig['sha'])
    outs[1].update(route=old['route'],charges=evidence(old,iv),raw_sha256=old['sha'])
    outs[2].update(route=r['feature_e_route'],charges='not recorded')
    norm=nearest(iv[0],m)
    need(norm==nearest(iv[1],m),'nearest outside one cell')
    for y,d in zip((b1,base,fe),outs,strict=True):
        if y is not None:d['nearest_true_target']=y==norm
    possible=accuracy(norm,iv)=='A'
    need(possible==(l=='A' or saved.get('positive_below_grid')==False),'format attainability')
    if not possible:
        minpos=F(1,1<<{'FP64':1074,'FP32':149,'BF16':133}[m])
        need(iv[0]>0 and 11*iv[1]<10*minpos,'unattainable proof')
    record=dict(build1=outs[0],lantern45=outs[1],feature_e=outs[2],build1_to_fe=b+c,lantern45_to_fe=l+c,
                legal_word_exists=possible,nearest_first='0x'+narrow(norm,m)[:len(narrow(norm,m))//64][::-1].hex(),
                common_accurate_same_bytes=base==fe if l+c=='AA' else None)
    if l+c=='AA' and base!=fe:
        need(m=='FP64' and base[8:]==fe[8:]==bytes(504),'different vector form')
        record['axis0_difference_in_words']=int.from_bytes(fe[:8],'little')-int.from_bytes(base[:8],'little')
        for n,p in (('lantern45',base),('feature_e',fe)):
            value=F(struct.unpack_from('<d',p)[0])
            need(iv[0]>0,'positive target')
            err=[abs(value/x-1) for x in iv]
            record[n]['relative_error_bounds']=[str(0 if iv[0]<=value<=iv[1] else min(err)),str(max(err))]
    return record

def cross_grid(old,subsets,claims,stored):
    # Full physical comparison for all overlap candidates from both independent lists.
    p=old/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip'
    matched={}
    with openzip(p,RC1) as z,z.open(p.stem+'/evidence/raw.txt') as f:
        for i in range(618):
            g=[f.readline() for _ in range(19)]
            if i not in subsets:continue
            suite,name,q,packets=subsets[i]
            _,num,Q,words=g[0].split()
            need(int(num)==i and bytes.fromhex(Q.decode())==q,'cross-grid query')
            need(sha(bytes.fromhex(words.decode()))==stored[name]['stored_bf16_sha256'],'cross-grid stored words')
            got=[bytes.fromhex(k.decode()) if k!=b'-' else b'' for k in (line.split()[-1] for line in g[1:9])]
            need(packets==got and len(packets)==8,'cross-grid frames')
            for (mode,fb),line in zip(SETTINGS,g[9:15],strict=True):
                u=line.decode().split()
                need((u[0],int(u[1]),int(u[2]),int(u[3]))==('R',i,MODES.index(mode),int(fb)),'setting')
                same=claims[suite,name,mode,fb]
                need((same['build1_407_delivered_vec64_hex'] or '-')==u[-1],'original final word comparison')
                need(same['build1_407_route']==('fast','tier1a','tier1b','refused')[int(u[5])],'original internal path')
            matched[i]=name
        need(not f.read(1) and set(subsets)==set(matched),'grid scope')
    return dict(sorted(matched.items()))

def table(rr,field):
    def count(items):
        c=Counter(r[field] for r in items)
        return {a+b:c[a+b] for a in 'AWR' for b in 'AWR'}
    return {'all':count(rr),'by_setting':{m+('/ON' if flag else '/OFF'):count(
            [r for r in rr if r['mode']==m and r['fallback']==flag]) for m,flag in SETTINGS}}
def controls(rows,links,cases):
    out={}
    def reject(label,fn):
        try:fn()
        except ValueError as e:out[label]='rejected: '+str(e)
        else:raise ValueError('bad control '+label)
    k=('defaults','tail_704','FP64',False)
    r=rows[k];link=links[k];a=cases['tail_704']
    verify_map(r,link,a)
    rr=list(rows.values())
    need(keyed(rr[::-1])==rows,'key order')
    out['reordered']='accepted'
    reject('missing',lambda:keyed(rr[:-1]))
    reject('duplicate replacing one record',lambda:keyed(rr[:-1]+rr[:1]))
    reject('integer fallback',lambda:key({**r,'fallback':0}))
    reject('different query-inclusive digest',lambda:verify_map(r,link,{**a,'expanded_wire_with_query_sha256':a['framed_wire_sha256']}))
    reject('wrong switch link',lambda:verify_map(r,links['defaults','tail_704','FP64',True],a))
    reject('mismatch to recorded path',lambda:verify_map(r,{**link,'feature_e_route':'refused'},a))
    reject('different producer digest',lambda:vector({**r,'feature_e_output_f64le_sha256':'0'*64},'feature_e'))
    x=list(r['feature_e_delivered_vec64']);x[-1]=-0.0
    reject('signed zero in only one representation',lambda:vector({**r,'feature_e_delivered_vec64':x},'feature_e'))
    reject('refusal with a return',lambda:vector({**r,'feature_e_result':'DECLINE','feature_e_route':'refused'},'feature_e'))
    x[-1]=1.0;b=struct.pack('<64d',*x)
    changed={**r,'feature_e_delivered_vec64':x,'feature_e_delivered_vec64_hex':b.hex(),'feature_e_output_f64le_sha256':sha(b)}
    need(vector(changed,'feature_e')==b and accuracy(b,(F(a['lo']),F(a['hi'])))=='W','self-consistent changed coordinate')
    out['self-consistent wrong last coordinate']='wrong'
    z=struct.pack('<64d',10,*([0]*62),1)
    need(accuracy(z,(F(10),F(10)))=='A','equality')
    out['exact one tenth equality']='accurate'
    need(accuracy(bytes(512),(F(0),F(0)))=='A' and accuracy(bytes(512),(F(1,1<<1500),F(1,1<<1500)))=='W','zero')
    out['exact zero']='accurate'
    out['zero for tiny positive']='wrong'
    reject('off-grid BF16',lambda:narrow(struct.pack('<d',1+2**-20)+bytes(504),'BF16'))
    reject('off-grid FP32',lambda:narrow(struct.pack('<d',1+2**-40)+bytes(504),'FP32'))
    return out

def run(old,b5,out):
    blob,claims,lineids,links,facts,ledger=read_observations(old,b5)
    frames=lines(pin((old/'pinned-intake/FRAME-IDENTITIES.jsonl').read_bytes(),FRAMES))
    need([v['index'] for v in frames]==list(range(618)),'frame count')
    cases={};matched={};joined=[];source={}
    l=old/'inputs/Lantern45-20261227T184944Z-b1110bd7db404b17.zip'
    with openzip(l,L45) as z:
        matrix={}
        for r in csv.DictReader(io.StringIO(z.read('payload/results/rows.csv').decode())):
            name=r['case'],r['mode'],r['selective_fallback']=='on'
            need(name not in matrix,'table duplicate')
            matrix[name]=r
        need(len(matrix)==180,'CSV denominator')
        for suite in ('defaults','router'):
            orig,ref,pins=old_transcripts(z,suite)
            source[suite]=pins
            for name,s in ref.items():
                obs,g=physical(s)
                L,H,methods=target(g)
                a=facts[name]
                need(all(obs[k]==a[k] for k in a.keys()&obs.keys()) and suite==a['suite'],'input facts')
                need(max(L,F(a['target_lo']))<=min(H,F(a['target_hi'])),'independent targets disagree')
                compact=[r['index'] for r in frames if r['wire_sha256']==obs['framed_wire_sha256']]
                expanded=[r['index'] for r in frames if r['wire_sha256']==obs['expanded_wire_with_query_sha256']]
                exact=[r['index'] for r in frames if r['query_sha256']==obs['query_fp32_sha256']
                       and r['stored_sha256']==obs['stored_bf16_sha256'] and r['packets']==obs['parts']]
                need(exact==compact,'wire-only overlap does not establish physical identity')
                for i in exact:
                    need(i not in matched,'conflicting associations')
                    matched[i]=(suite,name,s['q'],s['p'])
                info=dict(**obs,case=name,suite=suite,lo=str(L),hi=str(H),**methods,
                          matching_indices=exact,cross_domain_hits=expanded)
                cases[name]=info
                for mode,fb in SETTINGS:
                    k=(suite,name,mode,fb);row=claims[k];saved=ledger[name,mode,fb]
                    verify_map(row,links[k],info)
                    for m in ('query_fp32_sha256','expanded_wire_with_query_sha256','stored_bf16_sha256'):
                        need(saved[m]==obs[m],'ledger identity '+m)
                    r=compare_one(row,orig[name]['r'][mode,fb],s['r'][mode,fb],saved,(L,H))
                    table_row=matrix[name,mode,fb]
                    need(table_row['outcome']==saved['reported_outcome'] and table_row['first_word']==r['lantern45'].get('first',''),'CSV check')
                    joined.append(dict(case=name,mode=mode,fallback=fb,suite=suite,**r,
                        cobalt_line_sha256=lineids[k],expanded_query_wire_sha256=obs['expanded_wire_with_query_sha256']))
    keys={(v['stored_bf16_sha256'],v['query_fp32_sha256']) for v in cases.values()}
    need(len(keys)==len(cases)==30 and len(joined)==180,'unique request count')
    overlaps=cross_grid(old,matched,claims,cases)
    groups={}
    for role in ('build1','lantern45','feature_e'):
        items=[r[role] for r in joined]
        groups[role]=dict(states=dict(Counter(s['state'] for s in items)),
                          delivered_nearest_to_true_target=sum(bool(s.get('nearest_true_target')) for s in items),
                          proxy=dict(Counter(s['charges']['proxy'] for s in items if isinstance(s['charges'],dict))),
                          failed_pre_sum=sum(not s['charges']['pre_sum'] for s in items if isinstance(s['charges'],dict)),
                          failed_output_charge=sum(not s['charges']['output_charge'] for s in items if isinstance(s['charges'],dict)))
    identifiers=lambda rule:[f"{r['case']} {r['mode']} {'ON' if r['fallback'] else 'OFF'}" for r in joined if rule(r)]
    # Missing evidence for the Feature E budgets must stay missing.
    groups['feature_e'].update(failed_output_charge=None,failed_pre_sum=None,proxy=None)
    byslot={(s['case'],s['mode'],s['fallback']):s for s in joined}
    declines=[r for r in joined if r['feature_e']['state']=='R' and r['legal_word_exists']]
    for r in declines:
        need(r['fallback'] is False,'attainable refusal with fallback on')
        r['paired_on_witness']=byslot[r['case'],r['mode'],True]['feature_e']['requested_sha256']
    stats=dict(
        scope='Comparisons of the supplied addendum vectors conditional on the producer commitments. No new native execution. No candidate nominal or rounding proof, independent capture or complete Build 4 archive inferred.',
        pins=dict(build5_container=B5,feature_e_180_jsonl=ADD,feature_e_map=IMAP,lantern45_zip=L45,lantern45_ledger=CALLS,
                  lantern45_inputs=INPUTS,rc1_zip=RC1,rc1_frames=FRAMES,lantern45_transcripts_original_guard_O0_O3=source),
        states='A accurate, W wrong, R refused. Matrix pairs from row state to Feature E state. Absent evidence is separate.',
        requests=len(joined),unique_inputs=len(cases),folded_page_cases=sum(v['repeated_page_model'] for v in cases.values()),
        trailers=sum(len(v['parts'])==9 for v in cases.values()),digest_matches=len(joined),
        native_feature_e_transcript_pairs=0,independently_witnessed_pairs=0,qualification='HOLD',
        attainable_declines_with_paired_on_word=len(declines),
        historical_fixtures_with_multiple_indices=sum(len(v['matching_indices'])>1 for v in cases.values()),
        archived_618_matches=overlaps,overlap_legacy_settings=6*len(set(overlaps.values())),
        overlap_618_indexed_settings=6*len(overlaps),by_version=groups,
        build1_to_feature_e=table(joined,'build1_to_fe'),lantern45_to_feature_e=table(joined,'lantern45_to_fe'),
        feature_e_not_nearest=identifiers(lambda r:r['feature_e'].get('nearest_true_target') is False),
        triplets=dict(Counter(r['build1']['state']+r['lantern45']['state']+r['feature_e']['state'] for r in joined)),
        common_accurate_equal=sum(r['common_accurate_same_bytes'] is True for r in joined),
        common_accurate_changed=identifiers(lambda r:r['common_accurate_same_bytes'] is False),
        lost_lantern45=identifiers(lambda r:r['lantern45_to_fe']=='AR'),
        feature_e_legal_declines=sum(r['feature_e']['state']=='R' and r['legal_word_exists'] for r in joined),
        impossible=sum(not r['legal_word_exists'] for r in joined),
        controls=controls(claims,links,cases))
    need(stats['lantern45_to_feature_e']['all']==dict(AA=91,AW=0,AR=8,WA=0,WW=0,WR=0,RA=0,RW=0,RR=81),'change in pinned ledger')
    need(stats['attainable_declines_with_paired_on_word']==47 and stats['impossible']==42,'decline classification')
    need(stats['common_accurate_equal']==89 and stats['overlap_legacy_settings']==42,'identity table')
    need(all(r.get('axis0_difference_in_words')==664 and r['case']=='tail_704' for r in joined if r['common_accurate_same_bytes'] is False),'word differences')
    out.mkdir(mode=0o700)
    save(out/'addendum.json',(json.dumps(stats,sort_keys=True,indent=2)+'\n').encode())
    save(out/'fixtures.jsonl',b''.join(printjson(v) for v in cases.values()))
    save(out/'transitions.jsonl',b''.join(printjson(v) for v in joined))
    text=io.StringIO()
    w=csv.writer(text,lineterminator='\n')
    w.writerow(['suite','case','mode','fallback','build1','lantern45','feature_e','lantern45_word_0','feature_e_word_0','nearest_word_0','fe_grid_attainable','fe_equals_nearest','two_deliveries_equal','identity_scope'])
    for r in joined:
        w.writerow([r['suite'],r['case'],r['mode'],'ON' if r['fallback'] else 'OFF',r['build1']['state'],r['lantern45']['state'],r['feature_e']['state'],
                    r['lantern45'].get('first'),r['feature_e'].get('first'),r['nearest_first'],r['legal_word_exists'],r['feature_e'].get('nearest_true_target'),
                    r['common_accurate_same_bytes'],'producer digest match'])
    save(out/'transitions.csv',text.getvalue().encode())
    print(json.dumps(groups,sort_keys=True))
    print('producer-digest pairs',len(joined),'native physical pairs',stats['native_feature_e_transcript_pairs'],'controls',len(stats['controls']))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS compare.py EXTRACTED_OLD B5_ZIP NEW_OUT')
    run(*map(Path,sys.argv[1:]))

