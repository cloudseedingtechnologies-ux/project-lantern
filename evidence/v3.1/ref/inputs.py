"""Pinned external panel, then a single locally seeded stratified draw."""
import pathlib, hashlib, json, runpy, lzma
ROOT = pathlib.Path(__file__).resolve().parent
Q = tuple(range(-16,0))+tuple(range(1,17))
# Lock before seed. Six mass pairs, five wave pairs spanning ties and
# vanishing, six support sizes, two reflected contrast pairs. No retuning.
KEEP = (0,1,2,3,6,7,10,11,14,15,18,19,20,21,26,27,28,29,30,31,32,33,
        36,40,43,47,50,51,52,53,62,63)
def h(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v: raise ValueError(msg)
def verified():
    seed=json.loads((ROOT/'draw.json').read_bytes())
    pins=(ROOT/'freeze.json').read_bytes()
    need(h(pins)==seed['freeze'],'freeze')
    for f,expected in json.loads(pins)['sha256'].items():
        need(h((ROOT/f).read_bytes())==expected,f)
    return bytes.fromhex(seed['seed'])
def source():
    seed=verified()
    doc=json.loads((ROOT/'streams.json').read_bytes())
    blob=lzma.decompress((ROOT/'raw.xz').read_bytes())
    need(len(doc)==64 and len(blob)==64*20480,'demand size')
    for i,obj in enumerate(doc):
        b=blob[20480*i:20480*(i+1)]
        need(h(b)==obj['raw'],'demand digest')
        yield 'demand',obj['name'],b,tuple(obj['queries']),obj['family']
    generate=runpy.run_path(str(ROOT/'generate.py'))['cases']
    for i,(name,family,raw,qs) in enumerate(generate(seed)):
        if i in KEEP:
            need(name=='demand%02d'%i,'generator name')
            yield 'fresh','fresh%02d'%i,raw,tuple(qs),family
def records():
    known = set((ROOT/'prior.txt').read_text().splitlines())
    need(len(known)==368,'prior')
    names=set()
    co=list(source())
    need(len(co)==96,'stream count')
    for panel,name,b,qs,family in co:
        u=h(b)
        need(len(b)==20480 and u not in known and name not in names and tuple(sorted(qs))==Q,'identity/order')
        known.add(u)
        names.add(name)
    yield from co
def streams():
    for p,n,b,o,_ in records():
        yield p,n,b,o
