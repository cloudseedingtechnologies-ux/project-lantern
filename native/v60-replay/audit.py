from load import *
import subprocess,collections
def run(exe,fixtures):
 with open('jobs','wb') as f:
  f.write(struct.pack('<II',c.MAGIC_W134,len(fixtures)))
  for name,k,v,q,m,quant,tau,cap in fixtures:
   f.write(struct.pack('<10Id4I',64,64,q.shape[1],len(q),len(k)-len(q)+1,32,4,28,quant,1,tau,cap,m,64 if m<2 else 32,1))
   for a in (k,v,q):f.write(a.astype('<f4').tobytes())
 out=subprocess.run(['./'+exe,'--eval-v60-trace-bin','jobs','reply'],stderr=subprocess.PIPE)
 if out.returncode:raise ValueError(out.stderr[-500:])
 ids=iter([list(map(int,l.split()[1:])) for l in out.stderr.splitlines() if l.startswith(b'OPEN')])
 f=open('reply','rb')
 def u(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
 if u('II')!=(c.MAGIC_W134,len(fixtures)):raise ValueError()
 rows=[]
 for name,k,v,q,m,quant,tau,cap in fixtures:
  _,tag=u('dI')
  for s in range(len(q)):
   u('Id');arr=[]
   for i in range(q.shape[1]):
    snaps=[u('4I5d') for _ in range(4)]
    a,b,skip,*_=u('3I6d');y=np.array(u('192d')).reshape(3,64)
    opened=next(ids) if exe!='orig' else []
    if exe!='orig' and len(opened)!=b:raise ValueError()
    arr.append([a,b,skip,opened,snaps[-1][3],*snaps[-1][4:7],float(np.linalg.norm(y[0]-y[-1]))])
   rows.append([name,s,m,quant,tau,cap,tag,arr])
 if f.read() or next(ids,None)!=None:raise ValueError()
 return rows
def witness():
 k=np.zeros((65,64));v=k.copy();q=np.zeros((2,1,64))
 q[:,:,0]=1;k[:,0]=1-1/1024;k[-1,0]=1+1/1024
 v[:,0]=-.25;v[0,0]+=1/512;v[-1,0]=16
 return [('trap',k,v,q,m,1,.10,4) for m in range(6)]
if __name__=='__main__':
 for exe in ['orig','fix']:
  a=run(exe,witness())
  print(exe,'at step 2',a[1], 'unsound',sum(not x[-1][0][4] for x in a[1::2]))
 raw=[(t,k,v,q,m,quant,.15,cap) for t,k,v,q in data() for m in (range(6) if t.startswith('smol') else [0,1,4]) for quant in (0,1) for cap in (0,4)]
 rows=run('log',raw);fresh=run('fix',raw)
 print('configs',sum(len(x[-1]) for x in rows),'changed',sum(a!=b for a,b in zip(rows,fresh)),'bad',sum(not h[4] for x in rows for h in x[-1]),sum(not h[4] for x in fresh for h in x[-1]))
 Path('pages.json').write_text(json.dumps(rows,allow_nan=False))
 totals=collections.defaultdict(lambda:np.zeros(6,int))
 for t,s,m,quant,tau,cap,tag,heads in rows:
  opened=set()
  for a,b,skip,ids,*_ in heads:opened.update(ids if a else range(16))
  totals[t[:4],m,quant,cap]+=np.array([sum(x[0] for x in heads),len(heads),sum(x[2] for x in heads),16*len(heads),16-len(opened),16])
 for k,x in sorted(totals.items()):print(k,*x)
