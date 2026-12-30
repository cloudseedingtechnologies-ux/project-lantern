import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from pilot import *
def main():
 res=[]
 for n,r in [(34,1),(33,2),(32,3)]:
  A=solve(slack,[1024-abs(k)for k in x],n,r,r+6,50,14,300,500)
  candidates=sorted((g,t,n)for g,t,c in A if g>0)
  if candidates:print('best',log(candidates[0][0]),candidates[0][1], flush=True)
  res.extend(candidates)
 with (root/'z.json').open('x')as f:json.dump(sorted(res),f)
if __name__=='__main__':main()
