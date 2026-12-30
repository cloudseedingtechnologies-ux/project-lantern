"""Align by input identity and validate each ablation against the independent reader."""
import csv,io,hashlib,json,lzma,sys
from collections import Counter
from pathlib import Path
def require(b):
    if not b:raise ValueError('gate failed')
def read(b):return list(csv.DictReader(io.StringIO(b.decode())))
files=['parent','new','grid','width','split']
def summarize(data):
    parts=[read(data[k]) for k in files];a=sum(parts[:3],[])
    w,s=({r['key']:r for r in x} for x in parts[3:])
    require(len(a)==len({t['key'] for t in a})==len(w)==len(parts[3])==8036)
    require(len(s)==len(parts[4])==318)
    require(set(s)=={t['key']for t in a if t['margin_sign']=='?'})
    def yes(name):return int(t[name])
    for t in a:
        i=t['key'];b=w[i];x=s.get(i,b)
        require(t['final_words']==t['nearest']==t['corrected_words'] and t['final_ok']==t['feasible'])
        require(len(t['nearest'])==256 and t['margin_sign'] in ('0','1','-1','?'))
        if t['margin_sign']!='?':require(int(t['margin_sign'])>=0 if yes('feasible') else int(t['margin_sign'])<0)
        require(t['projective_ok']==t['feasible'])
        require((b['sign']=='?')==bool(int(b['over'])))
        require(x['sign']!='?' and (int(x['sign'])>=0)==bool(yes('feasible')))
        require(not int(x['over']) and max(int(b['peak']),int(x['peak']))<=2559)
        require(int(x['steps'])<=192 and int(x['products'])<=8192)
        t.update(guard=b['guard'],bounded=int(b['sign'] not in ('?','-1')),split=int(int(x['sign'])>=0),
                 unresolved=int(i in s),ties=int(t['margin_sign']=='0' and int(t['nearest'],16)>0),
                 zeros=int(t['margin_sign']=='0' and int(t['nearest'],16)==0),
                 gains=(1-yes('old_ok'))*yes('corrected'),losses=yes('old_ok')*(1-yes('corrected')),
                 extra=int(int(t['bits'])>184),extra_plain=int(int(t['plain_bits'])>184))
        for k in 'old_ok guard bounded split unshifted symmetric corrected'.split():require(0<=yes(k)<=yes('feasible'))
        require(yes('symmetric')<=yes('corrected'))
    keys='feasible old_ok unshifted symmetric corrected guard bounded split projective_ok final_ok unresolved gains losses ties zeros extra_plain extra'.split()
    out=io.StringIO();wr=csv.writer(out,lineterminator='\n')
    wr.writerow(['scope','name','n']+keys)
    for tag in ['all','group','family']:
        for x in (['combined'] if tag=='all' else list(dict.fromkeys(t[tag]for t in a))):
            rows=a if tag=='all' else [t for t in a if t[tag]==x]
            wr.writerow([tag,x,len(rows)]+[sum(int(t[k])for t in rows)for k in keys])
    stats={k:dict(Counter(t[k] for t in a)) for k in ['bits','plain_bits','referee_bits','margin_sign']}
    stats.update(direction_gains=[t['label'] for t in a if int(t['corrected'])>int(t['symmetric'])],
        peak_euclidean=max(int(t['steps'])for t in a),total_euclidean=sum(int(t['steps']) for t in a),
        split_peaks={k:max(int(t[k])for t in parts[4]) for k in ['steps','products','peak']},
        direct_over=sum(int(t['over']) for t in parts[3]),
        contact_hits=sum(int(t['contact']) for t in parts[4]),
        post_subtract_peak=max(int(t['gcd_peak']) for t in a),
        contacted_sha256=hashlib.sha256(b''.join(bytes.fromhex(t['key']) for t in a if int(t['corrected'])>int(t['symmetric']))).hexdigest(),
        ordered_sha256=hashlib.sha256(b''.join(bytes.fromhex(t['key']) for t in a)).hexdigest(),
        ledgers={k:dict(bytes=len(data[k]),sha256=hashlib.sha256(data[k]).hexdigest()) for k in files})
    return out.getvalue().encode(),(json.dumps(stats,indent=2,sort_keys=True)+'\n').encode()
if __name__=='__main__':
    directory=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir()
    data={k:(directory/(k+'.csv')).read_bytes() for k in files}
    a,b=summarize(data)
    (dest/'Lantern_v2_7_Results.csv').write_bytes(a)
    (dest/'ledger.json').write_bytes(b)
    for k in files:(dest/(k+'.csv.xz')).write_bytes(lzma.compress(data[k],preset=3))
