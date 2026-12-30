"""Non-portable, one-thread traced allocation samples. No timing claims."""
from pathlib import Path
import sys,gc,tracemalloc,json,platform
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import c,cases,need
import packed_bank as old

def measured(fn,x):
    gc.collect()
    tracemalloc.start(1)
    obj=fn(x)
    live,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return obj,dict(traced_live_bytes=live,traced_peak_bytes=peak)

def sample():
    runs=[]
    for name,state in cases():
        if name not in ('empty','highest rank 65536','dense envelope'):continue
        for mode in ('shift','mixed','composition'):
            en=c.pack if mode=='composition' else lambda x:old.pack(x,mode)
            de=c.unpack if mode=='composition' else lambda x:old.unpack(x,mode)
            need(de(en(state))==state,'warmup')
            buf,x=measured(en,state)
            replica,y=measured(de,buf)
            need(replica==state,'roundtrip')
            runs.append(dict(name=name,layout=mode,frame_bytes=len(buf),pack=x,unpack=y))
    return dict(python=platform.python_version(),implementation=platform.python_implementation(),
       scope='Process-local CPython tracemalloc after warmup. Excludes input, includes output. No RSS or worst-case claim.',
       trials=runs)
if __name__=='__main__':
    print(json.dumps(sample(),sort_keys=True,indent=2))
