"""Expected behavior of the two in-memory router campaigns. No native execution."""
import json
import struct
import zlib
from fractions import Fraction as Q
from decimal import Decimal, localcontext, Context

from references import choose
import verify_router as pair
import verify_defaults as single

BAD='FALSE ACCEPT'
GOOD='CORRECT ACCEPT'
NO='DECLINE'
FAST_BAD=('positive_tail','unit_tail','tail_708_threequarters','tail_709','tail_720','tail_744','tail_768')
BAD_SHIFT=('constant_shift','constant_28')
NEAR=('near_pair','near_unit_pair','near_translated','near_one_page','first_carry')


def expect(case,grid,patched,enabled):
    """Decisions registered from the discovery run. All three delivery modes agree."""
    if grid=='defaults':
        if case in ('tail_704','tail_708','tail_708_half'):
            return 3,NO
        if case in FAST_BAD:
            return 0,BAD
        if case in BAD_SHIFT:
            return (2,BAD) if enabled else (3,NO)
        if case in ('constant_threshold','constant_edge'):
            return (2,GOOD) if enabled else (3,NO)
        return 0,GOOD
    if case.endswith('_constant'):
        return 0,GOOD
    if not enabled:
        return 3,NO
    wrong=case in NEAR or case=='sum_pair' or (case=='divider_pair' and not patched)
    return 2,BAD if wrong else GOOD


def tail_checks(defaults):
    """Independent high precision comparison, auxiliary to the rational enclosure."""
    tests=[]
    with localcontext(Context(prec=160)):
        for name,item in defaults['inputs'].items():
            if 'gap' not in item:
                continue
            gap=Q(item['gap'])
            x=Decimal(gap.numerator)/gap.denominator
            weight=(-x).exp()/(131+(-x).exp())
            c,r=map(Q,[item['first_weight_center'],item['first_weight_radius']])
            signal=Q(item['amplitude'])
            lo,hi=map(Q,item['target_interval'])
            # The exact singleton at gap zero is 1/132. A decimal rendering
            # of this periodic fraction cannot be inside a singleton.
            o=Q(1,132) if gap==0 else Q(weight)
            if gap==0:
                tests.append(choose('weight.uniform-decimal-bracket',True,
                    Q(weight.next_minus()) < o < Q(weight.next_plus())))
            known=c-r<=o<=c+r
            tests.append(choose('weight.'+name,[True,True],
                        [lo<=o*signal<=hi,('PASS' if known else 'FAIL')==item['first_weight_interval']]))
    target=defaults['inputs']['positive_tail']
    low,high=map(Q,target['target_interval'])
    tests.append(choose('tail.nonzero-normal-target',[True,True,True,True],
         [low>Q(1,1<<1022),Q(4849,10**309)<low<=high<Q(4850,10**309),
          target['first_weight_center']=='0',target['first_weight_radius']=='0']))
    return tests


def controls(root,results):
    tests=[]
    for grid in ('defaults','routes'):
        d=results[grid]
        path=root/'evidence'/grid
        a=json.loads((path/'native.json').read_bytes())
        b=json.loads((path/'repeated.json').read_bytes())
        tests.append(choose('second-build.'+grid,[True]*4,[
            {a['python'],b['python']}=={'3.12.14','3.13.5'},
            all(b[k]==v for k,v in a.items() if k!='python'),
            b['matches_capture']==dict.fromkeys(a['transcripts'],True),
            len(a['transcripts'])==4]))
        for variant,table in d.items():
            changed=variant=='isolated_change'
            label=grid+'.'+variant+'.'
            n=48 if grid=='defaults' else 18 if changed else 21
            tests.append(choose(label+'quarantine',['FAIL','HOLD',False,0,0,n,False],[
                table['status'],table['qualification'],table['historical_attestation'],
                table['conditional_failures'],table['output_diagnostic_misses'],
                table.get('pre_misses',table.get('insufficient_pre_ceilings')),
                any(r['credit'] for r in table['rows'])]))
            for name in table['inputs']:
                expected=[]
                for mode in ('FP64','FP32','BF16'):
                    for enabled in (True,False):
                        status,outcome=expect(name,grid,changed,enabled)
                        expected.append([mode,enabled,status,outcome,
                                       None if outcome==NO else outcome==GOOD])
                actual=[]
                for row in table['rows']:
                    if row['case']!=name:
                        continue
                    bounded=row.get('ceiling_contains_error')
                    if grid=='defaults':
                        bounded={'NOT APPLICABLE':None,'PASS':True,'FAIL':False}.get(row['pre_check'],'?')
                    actual.append([row['mode'],row.get('fallback',row.get('selective')),row['status'],row['result'],bounded])
                tests.append(choose(label+name,expected,actual))
            if grid=='defaults':
                tests.append(choose(label+'gap-vs-zero',[42,6,21,sorted((*FAST_BAD,'true_zero')),9],[
                    table['false_by_route']['fast'],table['false_by_route']['tier1b'],table['disabled_wrong'],
                    table['first_weight_misses'],table['default_counts'][BAD]]))
                items=[r for r in table['rows'] if r['default_call']]
                tests.append(choose(label+'pair',[18,'5/4','1/4','0','1','0','0','undefined'],
                    [len(items),items[0]['delivered'],items[0]['relative_error'],items[1]['delivered'],
                     items[1]['relative_error'],items[1]['proxy'],items[1]['budget'][-1],
                     next(r['relative_error'] for r in items if r['case']=='true_zero')]))
            else:
                tests.append(choose(label+'paired-targets',['5/4']*15+['65537','65537','65536'],
                    [r['first_ratio'] for r in table['rows'] if r['fallback'] and r['case'] in (*NEAR,'sum_pair')]))
    tests.extend(tail_checks(results['defaults']['original']))
    # Independent boundary/equality tests for the square-root-free conditional inequality.
    for j,(h,z,b,want) in enumerate([(1,1,0,True),(0,0,1,False),(0,0,0,True),
                                 (1,Q(11,10),0,True),(1,Q(11001,10000),0,False),
                                 (1,1,Q(1,11),True),(1,1,Q(1,11)+Q(1,1<<80),False)]):
        flag=pair.gate_checks([h],[z],[0,0,0,0,0,b])['conditional_10pct']
        tests.append(choose('conditional.'+str(j),want,flag))
    return tests


def malformed(root):
    """Change only a private in-memory transcript copy. The archived reports remain intact."""
    tests=[]
    for key,module in (('routes',pair),('defaults',single)):
        raw=(root/'evidence'/key/'original-O0.txt').read_bytes()
        lines=raw.decode('ascii').splitlines()
        k=next(i for i,s in enumerate(lines) if s.startswith('R '))
        def check(name,data):
            try:
                module.examine(data)
            except (ValueError,OverflowError):
                blocked=True
            else:
                blocked=False
            tests.append(choose(key+'.invalid.'+name,True,blocked))
        def change(label,i,j,value):
            temp=lines.copy()
            fields=temp[i].split(' ')
            fields[j]=value
            temp[i]=' '.join(fields)
            check(label,('\n'.join(temp)+'\n').encode('ascii'))
        check('truncated',raw[:-30])
        check('trailing',raw+b'R 0\n')
        check('omission',b'\n'.join(raw.splitlines()[1:])+b'\n')
        check('duplicate',raw.split(b'\n',1)[0]+b'\n'+raw)
        change('query',0,5,'0'*512)
        change('bad-size',1,2,'1')
        change('hot',1,3,'0'*len(lines[1].split(' ')[3]))
        change('metadata',2,3,'0'*1664)
        meta=bytearray.fromhex(lines[2].split(' ')[3])
        meta[538]^=1
        struct.pack_into('<I',meta,828,zlib.crc32(meta[:828]))
        change('inconsistent-table-updated-crc',2,3,meta.hex())
        change('cold-layer',4,3,'f'*len(lines[4].split(' ')[3]))
        change('wrong-status',k,4,'0')
        change('inconsistent-success',k,3,'0')
        change('invalid-counter',k,5,'01')
        change('missing-output',k,11,'-')
        change('budget-negative',k,9,struct.pack('<6d',-1,0,0,0,0,0).hex())
        change('understated-components',k,9,struct.pack('<6d',1,0,0,0,0,0).hex())
        change('nonfinite',k,11,(struct.pack('<d',float('nan'))+bytes(504)).hex())
        change('mode-mismatch',k+2,11,(struct.pack('<d',1.+2.**-36)+bytes(504)).hex())
        change('reversed',k,2,'0')
        if key=='routes':
            change('trailer',9,3,'f'*348)
        else:
            change('weight',9,3,(struct.pack('<d',-1.)+bytes(1048)).hex())
        # Also test an accurate, well-formed replacement output. It cannot grant credit.
        first=lines[k].split(' ')
        x=(struct.pack('<d',1.)+bytes(504)).hex()
        first[9:]=['0'*96,x,x]
        temp=lines.copy()
        temp[k]=' '.join(first)
        updated=module.examine(('\n'.join(temp)+'\n').encode('ascii'))['rows'][0]
        tests.append(choose(key+'.accurate-alternate',[GOOD,False],[updated['result'],updated['credit']]))
    return tests
