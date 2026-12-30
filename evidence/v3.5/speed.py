"""Optional CPU cost trial. Output sample CSV to stdout, never change saved results."""
from pathlib import Path
from time import process_time_ns as ns
import sys,csv,runpy,hashlib
R=Path(__file__).resolve().parent
C=runpy.run_path(str(R/'compact/replay.py'));W=C['word60'];H=lambda x:hashlib.sha256(x).digest()
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow(('rep','panel','reader','packed','encode_ns','open_ns','all_probes_ns','requests','sha256'))
for r in range(4):
    for i,p in enumerate(['dev','new1','new2','new3']):
        g,x=C['source'](R/('parent/paired' if p=='dev' else 'fresh/'+p))
        # Flood order probes every address exactly once. Truth checks are outside the clock.
        order=[int(a['addr'])for a in csv.DictReader(open(R/'targets'/('targets.csv'if p=='dev'else p+'.csv'))) if a['trace']=='flood']
        if sorted(order)!=list(range(3072)):raise ValueError()
        expected=[x[u//32][u%32]for u in order]
        for arm in (['compact','flat'] if (r+i)%2 else ['flat','compact']):
            t=ns()
            if arm=='compact':
                packet,_=C['encode'](g,x)
            else:packet=b'FLOT'+g+b''.join(W.pack(q)for q in x)
            pin=H(packet)
            t1=ns()
            if arm=='compact':
                data=C['bind'](packet,g,pin)
            else:
                if H(packet)!=pin or packet[4:36]!=g:raise ValueError()
                data=packet
            t2=ns()
            if arm=='compact':got=[C['get'](data,j)[0]for j in order]
            else:
                got=[]
                for j in order:
                    k,q=divmod(j,32);off=36+k*240+(q*15>>1)
                    got.append(W._read((int.from_bytes(data[off:off+8],'little')>>((q&1)*4))&W.MASK))
            t3=ns()
            if got!=expected:raise ValueError('wrong')
            w.writerow((r,p,arm,len(data),t1-t,t2-t1,t3-t2,len(got),pin.hex()))
            sys.stdout.flush()
