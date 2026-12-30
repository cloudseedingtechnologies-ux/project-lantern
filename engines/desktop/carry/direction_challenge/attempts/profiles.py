from runpy import run_path
globals().update({k:v for k,v in run_path('tune.py').items() if not k.startswith('__')})
def shapes():
 for j in range(12,28):
    m=(618*j+500)//1000
    for h in range(-1,2):
        sig=(j,m,j-m+h)
        seq=tuple(d for r in sig for d in range(1,r+1))
        if sum(seq)%2==0: continue
        p=poly(seq)
        print(sig,len(seq),len(p),max(map(abs,p)),round(sum(log2(s[x]/Q) for x in seq),2))
def test():
 for w,cnt,extra in [(400,5,48),(384,5,128),(336,6,32),(448,4,256)]:
    params=(w,(cnt*H(w)+H(extra))*4//3>>126,274,cnt*32)
    a,b,d,steps,main=tune(*params)
    print('tangent',w,a,b,d)
    if b<-270:break
 for w,cnt in [(192,5),(204,5)]:
    a,b,d,steps,main=tune(w,(cnt*H(w)+H(1024-w*cnt))*4//3>>126,201,cnt*32)
    print('slant',w,a,b,d)
 print(process_time())
if __name__=='__main__':shapes();test()
