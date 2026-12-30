"""Print deterministic highlights, including how often the objectives differ."""
import csv,json,sys,collections as cl
from pathlib import Path
d=Path(sys.argv[1]) if len(sys.argv)>1 else Path('observed')
r=json.loads((d/'results.json').read_text())
for panel,p in [('archive',''),('shift','shift_')]:
    front=cl.defaultdict(list)
    for row in csv.DictReader((d/(p+'frontier.csv')).open()):front[row['sample'],row['tau']].append(row)
    print(panel, 'frontier sizes',dict(cl.Counter(len(a) for a in front.values())))
    print('Minimum paired blocks at minimum wire bytes',sum(int(a[0]['V_paired_blocks']) for a in front.values()))
    print('Minimum wire bytes at minimum paired blocks',sum(int(a[-1]['logical_bytes']) for a in front.values()))
    print('mode                 bytes / equal wire minima / paired blocks / separate blocks / refinements')
    for m in ('carbon','four','ratio_only','joint','slack','scout_carbon','scout_slack','block_only','scout_block','oracle'):
        a=r[panel][m]
        print(f'{m:18}',a['bytes'],a['oracle_matches'],a['paired_blocks'],a['separate_blocks'],a['rescues'])
