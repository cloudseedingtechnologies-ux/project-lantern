"""Sequential single-thread end-to-end measurements for an existing test cohort.

Unix only. Includes startup, input construction, dictionary setup, all attempts
and writing proofs, decisions and timers to fresh directories. Meta verification
and comparison happen afterwards and are excluded.
"""
import os,sys,time,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixed import dump,need

def bench(src,dest,tags):
    dest.mkdir(mode=0o700)
    records=[]
    for i,tag in enumerate(tags):
        slug=f'{i:02d}_{tag}'
        target=dest/slug
        cmd=[sys.executable,'-IB',str(Path(__file__).with_name('propose.py')),str(src),str(target),tag]
        with (dest/(slug+'.log')).open('xb') as l:
            t=time.monotonic()
            proc=subprocess.Popen(cmd,stdout=l,stderr=subprocess.STDOUT)
            pid,status,usage=os.wait4(proc.pid,0)
            proc.returncode=os.waitstatus_to_exitcode(status)
            elapsed=time.monotonic()-t
            need(proc.returncode==0,'failed run '+slug)
        info=json.loads((target/'summary.json').read_bytes())
        timing=json.loads((target/'timing.json').read_bytes())
        rec=dict(tag=tag,index=i,user=usage.ru_utime,sys=usage.ru_stime,cpu=usage.ru_utime+usage.ru_stime,
                 wall=elapsed,peak_rss_linux_kib=usage.ru_maxrss)
        rec.update({k:info[k] for k in ['counts','sum_attempted','sum_final','max_final','proof_calls',
                                        'decisions_sha256','proof_source_sha256','d64_sha256']})
        rec.update({k:timing[k]for k in ['python','numpy','scipy','options','cpu_s','tally']})
        for col in ('peak_scratch_bytes','peak_trigger_bytes'):
            rec['tally'][col]=max(block.get(col,0)for key,block in timing['timing'])
        records.append(rec)
        dump(dest/(slug+'.json'),rec)
        print(slug,rec['cpu'],rec['wall'],rec['counts'],rec['sum_final'],rec['max_final'],flush=True)
    dump(dest/'timings.json',records)

if __name__=='__main__':
    os.umask(0o077)
    bench(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:] or ['mirror','tiltfused','tiltfused','mirror','mirror','tiltfused'])
