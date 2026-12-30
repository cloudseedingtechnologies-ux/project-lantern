import csv
r=list(csv.DictReader(open('results.csv')))
old=list(csv.DictReader(open('plan.csv')))
def s(a,k):return sum(int(x[k]) for x in a)
for h in ('','smol','gpt'):
 o=[x for x in old if h in x['sample']]
 print(h,len(o),s(o,'dense'),s(o,'reads'))
 for c in '01':
  for m in '01':
   a=[x for x in r if x['clip']==c and x['shrink']==m and h in x['label']]
   ds=[int(x['reads'])-int(y['bytes']) for x,y in zip(o,a)]
   print(c,m,s(a,'bytes'),round(100*(1-s(a,'bytes')/s(a,'dense')),3),s(a,'steps'),s(a,'adjusted'),sum(v>0 for v in ds),sum(v<0 for v in ds),max(float(x['max_relative'])/float(x['tau']) for x in a))
import re
def size(row,old):
 a=list(map(int,re.findall(r'\d+',row['final' if old else 'levels'])))
 checkbytes=int(row['dense'])-512*256+sum((13184 if old else 13248)+1024*x+64*(x>0 and not old) for x in a)
 if checkbytes!=int(row['reads' if old else 'bytes']):raise ValueError(row)
 return sum(((13184 if old else 13248)+1024*x+64*(x>0 and not old)+4095)//4096 for x in a)
b=[size(x,True) for x in old]
print('V64 cold blocks',sum(b))
for c in '012':
 a=[x for x in r if x['clip']==c and x['shrink']=='1']
 l=[size(x,False) for x in a]
 print('mode',c,len(a),s(a,'bytes'),s(a,'steps'),s(a,'adjusted'),sum(l),sum(i>j for i,j in zip(b,l)),sum(i<j for i,j in zip(b,l)),max(float(x['max_relative'])/float(x['tau']) for x in a))
for sector in '0123':
 a=[x for x in r if x['clip']==str(1+int(sector)) and x['shrink']=='1']
 controls=[x for x in csv.DictReader(open('control.csv')) if x['sector']==sector]
 def blocks(x):
  if sector=='3':
   from stripe import blocks as sb
   return sb(list(map(int,re.findall(r'\d+',x['levels']))))
  return size(x,False) if sector!='2' else 13+sum((int(v)+3)//4 for v in re.findall(r'\d+',x['levels']))
 if [(x['label'],x['tau']) for x in controls]!=[(x['label'],x['tau']) for x in a]:raise ValueError()
 diff=[int(x['blocks'])-blocks(y) for x,y in zip(controls,a)]
 print('control vs new',sector,s(controls,'bytes'),s(a,'bytes'),s(controls,'blocks'),sum(map(blocks,a)),sum(i>0 for i in diff),sum(i<0 for i in diff),s(a,'steps'),s(a,'adjusted'))
