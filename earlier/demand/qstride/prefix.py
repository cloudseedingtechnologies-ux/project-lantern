"""Rebuild startup and ordered prefix totals from the paid query records."""
from pathlib import Path
import csv,sys,hashlib,json
from collections import defaultdict,Counter
here=Path(__file__).resolve().parent


def need(t):
    if not t: raise ValueError('mismatch')


def read(table):
    with table.open(newline='')as f:
        return list(csv.DictReader(f))


def get_json(name):
    return json.loads((here/name).read_bytes())


def run(records):
    frozen=records/'scoreB'
    total=sum(int(r['setup'])for r in read(frozen/'setup.csv')if r['method']=='Branch102')
    patterns=defaultdict(Counter)
    input={}
    for r in read(frozen/'ledger.csv'):
        if r['method']!='Branch102':continue
        j=int(r['position'])
        patterns[j].update(queries=1,charge=int(r['credits']),rom=int(r['rom_bytes']))
        if r['stage']in('marked','refined'):
            key=(r['raw'],r['q'],j)
            need(key not in input)
            input[key]=int(r['credits'])
    need(set(patterns)==set(range(1,33))and all(z['queries']==64 for z in patterns.values()))
    startup={k:v['init']for k,v in get_json('finite.json')['policies'].items()}
    common=get_json('common.json')
    startup['Common']=common['startup']
    variants=defaultdict(lambda:defaultdict(Counter))
    for name,h in [('results.csv',get_json('assess.json')),('common.csv',common['experiment'])]:
        need(hashlib.sha256((here/name).read_bytes()).hexdigest()==h['ledger_sha256'])
        seen=set()
        for row in read(here/name):
            if row['panel']!='new':continue
            method=row['method']
            j=int(row['position'])
            key=(row['raw'], row['q'], j)
            need((method,key) not in seen and int(row['before'])==input[key])
            seen.add((method,key))
            variants[method][j].update(events=1,charge=int(row['after'])-int(row['before']),rom=int(row['rom_bytes'])-83)
    need(set(variants)==set(startup))
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('method,prefix,high,setup,public_init,frozen_cold,cold,warm_saved,cold_saved,frozen_rom_read_B,rom_read_B'.split(','))
    for name in sorted(variants):
        base=Counter()
        current=Counter()
        for i in range(1,33):
            base.update(patterns[i])
            current.update(variants[name][i])
            cold=base['charge']+1316+total
            candidate=base['charge']+current['charge']+startup[name]+total
            writer.writerow([name,i,current['events'],total,startup[name],cold,candidate,-current['charge'],cold-candidate,base['rom'],base['rom']+current['rom']])
        need(current['events']==len(input)==84)


if __name__=='__main__':
    run(Path(sys.argv[1]))
