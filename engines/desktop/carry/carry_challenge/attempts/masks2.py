from ast import literal_eval
exec(open('survey.py').read().split('if __name__')[0])
def see(hs,steps):
 hs=hs+[parse(s)+[j for j in (k,u) if j] for field in steps for a,s,k,u,w in field]
 print([m for m in range(1,34) if all(any(x%m==0 for x in h) for h in hs)])
for line in open('one.txt'):
 if line.startswith('OK'):see([get('slope.txt',102)],literal_eval(line.split('[[',1)[0].replace('OK','[]')) if False else literal_eval(line[line.index('[['):]))
for fname in ('harder.txt','thread.txt'):
 for line in open(fname):
  if line.startswith('OK'):
    tags=line.split(' ')[1:(3 if fname=='harder.txt' else 2)]
    print([len(parse(t)) for t in tags],end=' ')
    see([parse(t) for t in tags],literal_eval(line[line.index('(['):]))
