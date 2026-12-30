"""Raw experiment. The only inputs to a reader are bank, signed tick and locked image."""
from pathlib import Path
import csv,lzma,hashlib,json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import reader210 as algo
from reader210 import p,old,require,arms
from parent.signed import data
from parent.prior.panel import canonical
def sha(s):return hashlib.sha256(s).hexdigest()
def code(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode('ascii')
def pack(words):return ''.join('%04x'%w for w in words)
def unpack(z):return tuple(int(z[i:i+4],16) for i in range(0,len(z),4))
def pins(name):
    f=root/name
    for line in f.read_text().splitlines():
        h,n=line.split('  ',1)
        require(sha((f.parent/n).read_bytes())==h,n)
def checkfreeze():
    for f in ('LOCK','PLAN','FREEZE','v29/SHA256SUMS'):pins(f)
    require(p.__file__==str(root/'v29/policy.py') and old.__file__==str(root/'v29/post/midpoint.py'),'module identity')
def roms():
    b=(root/'v29/evidence/signed.bin').read_bytes()
    z=(root/'evidence/wide.bin').read_bytes()
    require(b==p.compile_rom() and z==algo.rom_compile(),'ROM')
    return {k:z if k=='wide' else b for k in arms}
def tiny(arm,t):return 0<abs(t)<={'repair16':16,'repair321':321}.get(arm,0)
class Log:
    def __init__(self):self.events=[]
    def __call__(self,a,b):
        q,r=divmod(a,b)
        self.events.append([a.bit_length(),b.bit_length(),q.bit_length(),r.bit_length()])
        return q,r
    def record(self):
        return [len(self.events),max([i[0]for i in self.events]+[0]),max([i[1]for i in self.events]+[0]),sha(code(self.events))]
def measure(name,bank,t,image):
    wide=Log();short=Log()
    # Attach transparent counters only to the names resolved by the active arithmetic.
    require(all('divmod' not in vars(m) for m in [p,old,algo]),'counter')
    p.divmod=wide;old.divmod=short;algo.divmod=short
    try:w,v,n,l,h=algo.candidate(name,bank,t,image)
    finally:
        del p.divmod,old.divmod,algo.divmod
    require(len(wide.events)==64 and len(short.events)==7*tiny(name,t),'division schedule')
    require(max(max(x)for x in wide.events)<=2559 and all(a<=322 and b==34 for a,b,q,r in short.events),'division widths')
    return [pack(w),v,int(n),algo.strict(v,n),l,h,wide.record(),short.record()]
def oldids():
    keys=set()
    for fn in ('prior.csv','inputs.jsonl'):
        with lzma.open(root/'v29/evidence'/(fn+'.xz'),'rt')as f:
            if fn.endswith('csv'):keys.update(r['key']for r in csv.DictReader(f))
            else:keys.update(json.loads(r)[0]for r in f)
    keys.update(t['input']for t in json.loads((root/'v29/evidence/midpoint.json').read_text()))
    keys.update(t['key']for t in json.loads((root/'v29/evidence/separator.json').read_text()))
    return keys
def run(out):
    import fresh
    require(Path(fresh.__file__)==root/'fresh.py','unexpected generator')
    checkfreeze();pins('DRAW');pins('PRESEED')
    seed=bytes.fromhex((root/'SEED').read_text().strip())
    images=roms();ledger=oldids()
    seen=set();oriented=set();tags=set()
    with (out/'input.jsonl').open('xb')as x,(out/'raw.jsonl').open('xb')as y:
        for family,label,t,r in fresh.cases(seed):
            key=sha(canonical(t,r))
            require(key not in seen and (family,label)not in tags,'duplicate input or serial')
            bank,d,n=data(r,t)
            token=sha(code([abs(t),d,n]))
            seen.add(key);oriented.add(token);tags.add((family,label))
            x.write(code([key,token,family,label,t,r,int(key in ledger)])+b'\n')
            y.write(code([key,{a:measure(a,bank,t,images[a])for a in arms}])+b'\n')
    with (out/'RAW').open('x')as f:
        for n in ('input.jsonl','raw.jsonl'):print(sha((out/n).read_bytes()),' '+n,file=f)
    print('captured',len(seen),'oriented',len(oriented),'past overlaps',len(ledger&seen),'historical IDs',len(ledger),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
