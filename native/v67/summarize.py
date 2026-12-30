import csv,statistics,collections
def check(x):
    if not x:raise ValueError('summary mismatch')
def rows(p):
    with open(p,newline='') as f:return list(csv.DictReader(f))
tab=collections.defaultdict(lambda:[0,0,0])
for z in rows('io.csv'):
    key=(z['mode'],int(z['prefetch']),z['policy'])
    a=tab[key];a[0]+=int(z['blocks']);a[1]+=int(z['calls']);a[2]+=int(z['calls']=='1')
check(len(tab)==117 and len(rows('io.csv'))==6318)
for n,b,c in [(0,860,106),(5,900,71),(8,1027,55)]:
    check(tab['v66',n,'prefix'][:2]==[b,c])
with open('transfers.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['mode','prefetch','policy','blocks','requests','cases_in_one_call'])
    for k,v in sorted(tab.items()):w.writerow([*k,*v])
for m in ('v66','one','multi'):
    for p in (0,4,5,8):
        print(m,p,*(str(z)+' '+str(tab[m,p,z]) for z in ['ranges','bridge1','prefix']))
for name in ['v66_seal_ms','v67_seal_ms']:
    print(name,statistics.median(float(a[name]) for a in rows('timing.csv')))
