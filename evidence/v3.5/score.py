"""Separate, read-only ledger and signed-source join. No imports from the server."""
from pathlib import Path
import struct,hashlib,csv,json,statistics as S,sys,io
from collections import Counter
R=Path(__file__).resolve().parent
def chk(t,m):
    if not t:raise ValueError(m)
def sha(buf):return hashlib.sha256(buf).hexdigest()
def rows(path):return list(csv.DictReader((R/path).read_text().splitlines()))
def seal(name,buf):
    p=R/'results'/name
    if '--record'in sys.argv:
        with p.open('xb')as f:f.write(buf)
    chk(p.read_bytes()==buf,name)
def tab(name,lines):
    f=io.StringIO();a=csv.DictWriter(f,fieldnames=list(lines[0]),lineterminator='\n')
    a.writeheader();a.writerows(lines);seal(name,f.getvalue().encode())
def prep():
    chk(sha((R/'POLICY.sha256').read_bytes())==json.loads((R/'schedules.json').read_bytes())['lock'],'policy')
    for line in (R/'POLICY.sha256').read_text().splitlines():
        h,f=line.split('  ',1);chk(sha((R/f).read_bytes())==h,f)
    p=R/'parent';m=(p/'SHA256SUMS').read_bytes()
    chk(sha(m)=='2f282ee7aeb64219979ed0cfdbc51651d9b9c410bd485bf591b03307fbfd4031','EE34')
    pins={a[66:]:a[:64]for a in m.decode().splitlines()}
    files={v.relative_to(p).as_posix() for v in p.rglob('*') if v.is_file()}-{'SHA256SUMS'}
    chk(files=={s for s in pins if s.split('/')[0]in ('paired','firefly','bridge')},'prior membership')
    for f in files:chk(sha((p/f).read_bytes())==pins[f],f)
    return len(files)
def dec(w):
    no=(w&32767)==16383
    if no:chk(w<1<<35,'padding')
    if not no:chk(w<1<<60,'padding')
    mags=[]
    for j in range(4):
        c=((w>>(15+j*5))&31)if no else ((w>>(15*j))&32767)
        s=16 if no else 16384
        mags.append('%04x'%((32768 if c&s else 0)+(c&(s-1))))
    return ('IMPOSSIBLE' if no else 'YES',' '.join(mags))
def keyed(a,fs):
    d={tuple(r[k]for k in fs.split()):r for r in a}
    chk(len(a)==len(d),fs);return d
def main():
    summary=dict(unchanged_parent_files=prep())
    svc=keyed(rows('results/service.csv'),'panel trace reader mode')
    chk(len(svc)==144,'counts')
    clk=keyed(rows('targets/clock.csv'),'panel trace open')
    st=keyed(rows('targets/clockstats.csv'),'panel trace open')
    chk(len(st)==len(clk)==32,'clocks')
    for k,u in clk.items():
        m=svc[k[:2]+('local',k[2])];r=st[k]
        chk(m['clock']==u['digest'],k)
        for a,b in zip('qpeak max_latency batchpeak end batches startup'.split(),'max_waiting max_latency max_active end batches opening'.split()):
            chk(m[a]==r[b],(k,a,b))
    cpt=json.loads((R/'compact/results.json').read_bytes())
    details=[];changes=[];tot={'dev':Counter(),'fresh':Counter()}
    for p in ('dev','new1','new2','new3'):
        base='parent/paired' if p=='dev' else 'fresh/'+p
        orig=rows(base+'/costs.csv');calls=keyed(rows(base+'/calls.csv'),'name q')
        targets=rows('targets/'+('targets' if p=='dev' else p)+'.csv')
        chk(len(orig)==96 and len(calls)==3072 and len(targets)==12288,'targets')
        gen=cpt[p]['generation'];seen=set()
        for trace in ('regular','fast','flood','hot'):
            rec=svc[p,trace,'local','cold']
            packet=(R/'results'/(p+'-'+trace+'.bin')).read_bytes()
            chk(sha(packet)==rec['sha256'] and len(packet)==23*3072,'tape')
            truth=[r for r in targets if r['trace']==trace];C=Counter()
            h=hashlib.sha256();raws=set();tail=-1;last=None;bs=0;last_t=-2
            for i,(t,x,s,f,r,w)in enumerate(struct.iter_unpack('>IHIIBQ',packet)):
                a=truth[i];o=orig[x//32];q=x%32-16+int(x%32>=16);key=(p,gen,trace,i,t,x)
                chk(key not in seen and t>=last_t+2 and 0<=x<3072,'identity')
                last_t=t;seen.add(key);raws.add((o['raw'],q))
                chk((i,t,x,w)==tuple(int(a[e])for e in ('index','t','addr','word')),key)
                u=calls[o['name'],str(q)]
                chk(dec(w)==(u['result'],u['words']) and u['result']==a['verdict'],key)
                chk(r==0 and t<s<f<=t+2048,key)
                h.update(struct.pack('>II',s,f))
                if last!=(s,f):
                    if last:chk(tail==last[0]+1+2*bs and 1<=bs<=32,'bill')
                    chk(s>=tail,'overlap');bs=0;last=(s,f);tail=f
                bs+=1
                ans=u['result']=='YES';prior=int(a['all_union'])
                flags=[int(a[k])for k in ('flat','mixed','push_union')]
                chk(max(flags[:2])<=flags[2]<=prior<=1,'mask order')
                C['answers' if ans else 'strict_exclusions']+=1
                C['protected_answers'if ans else 'protected_exclusions']+=prior
                if ans:
                    C['flat']+=flags[0];C['mixed']+=flags[1];C['either']+=max(flags[:2])
                    C['flat_only']+=flags[0]*(1-flags[1]);C['beyond_pair']+=1-max(flags[:2])
                    C['over_mixed']+=1-flags[1]
                if not prior:
                    C['new_answers' if ans else 'new_exclusions']+=1
                    C['new_first_class']+=int(o['distinct'])*ans
                    changes.append(dict(panel=p,generation=gen,trace=trace,index=i,original=t,addr=x,stream=o['name'],raw_sha256=o['raw'],packet_sha256=o['packet'],q=q,start=s,finish=f,deadline=t+2048,verdict=u['result'],bf16_hex=u['words'],answer_credit=int(ans),first_class=int(o['distinct'])))
            chk(last[1]-last[0]==1+2*bs and 1<=bs<=32 and h.hexdigest()==rec['clock'],'last')
            chk(trace=='hot'or len(raws)==3072,'permutation')
            for k,z in zip(('new_answers','new_exclusions','protected_answers','answers','strict_exclusions'),('all_new','all_new_no','all_kept','YES','NO')):
                chk(C[k]==int(rec[z]),z)
            item=dict(panel=p,trace=trace,offers=3072,distinct_requests=len(raws),
             **{j:C[j]for j in 'flat mixed flat_only either over_mixed beyond_pair protected_answers new_answers answers protected_exclusions new_exclusions strict_exclusions new_first_class'.split()},
             lost_answers=0,lost_exclusions=0,logical_bytes=rec['reserved'],max_ticks=rec['max_latency'])
            details.append(item)
            tot['dev' if p=='dev' else 'fresh'].update(C)
        chk(len(seen)==12288,'unique')
    chk(all(x['trace']=='flood' for x in changes),'other changes')
    chk(len({(r['raw_sha256'],r['q'])for r in changes})==len(changes),'unique changes')
    tab('delivery.csv',details);tab('recovered.csv',changes)
    samples=rows('results/speed.csv');chk(len(keyed(samples,'panel rep reader'))==32,'clocks')
    med={}
    for tag in ('flat','compact'):
        rs=[r for r in samples if r['reader']==tag]
        for v in rs:
            chk(int(v['requests'])==3072,'probes')
            if tag=='compact':chk(v['sha256']==cpt[v['panel']]['sha256'],'probe')
        med[tag]={k:S.median(int(v[k])for v in rs) for k in ('encode_ns','open_ns','all_probes_ns')}
    summary.update(scheduled=tot,medians=med)
    data=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode()
    seal('score.json',data);print(data.decode())
if __name__=='__main__':main()
