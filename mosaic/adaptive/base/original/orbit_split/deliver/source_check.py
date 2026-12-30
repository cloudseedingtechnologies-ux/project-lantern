"""Reconstruct the included historical subset from a separately pinned Carry archive.

python3 -IBS source_check.py /path/to/Lantern-Desktop-Carry-v1.0.0.zip
Default operation is read-only. Use --out NEW_DIR to write a separate copy of the subset.
"""
from pathlib import Path
import csv, hashlib, io, json, lzma, os, sys, zipfile

HOME = Path(__file__).resolve().parent
ARCHIVE = "Lantern-Desktop-Carry-v1.0.0"
SHA = "25315e749b21191d702c2909ff1ed3a3acd447b327073cb51abdea91a31b8b40"
INDEX = "ef926c1ed3a7d995ce5d5163737f02d8895862c7146f191e141fd86356c705bb"
OLD_SHA = "b68767a8f29d929af09953d5f925602977edc4cf0d32589dce42ee230a572a78"
OLD_INDEX = "b9e595da63b84c6326aa2fab11fab801517e3d96d8398eb11477ab248710a54d"

SOURCE = (
    "atlas/bench.py", "atlas/kernel.py", "band/layers.py",
    "direction/cache.py", "halo/arithmetic.py", "halo/prism.py",
    "halo/store.py", "halo/visit.py", "plus/refine.py", "quartz/builder.py",
    "ridge/sparse.py", "split/limbs.py", "split/prepare522.py",
    "split/visit522.py", "study/fast.py"
)
FIXTURES = {
    "shistory": ("r02_nulls",),
    "sfresh": ("d00_arc", "d02_echo"),
    "switness": ("tightA",),
    "squest": ("c02_pivot", "c03_pivot"),
}

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(x):
    return hashlib.sha256(x).hexdigest()

def canonical(d):
    return (json.dumps(d, sort_keys=True, separators=(',', ':'))+'\n').encode('utf8')

def inventory(z, root, digest, count):
    raw = z.read(root+'SHA256SUMS')
    need(sha(raw)==digest, 'inventory pin')
    expected = {r[66:]:r[:64] for r in raw.decode().splitlines()}
    need(len(z.namelist())==len(set(z.namelist()))==count+1 and len(expected)==count, 'occurrences')
    need(set(z.namelist())=={root+t for t in expected}|{root+'SHA256SUMS'},'inventory names')
    for k, h in expected.items():
        need(sha(z.read(root+k))==h, k)
    return expected

def fixture(group, name, sources):
    data = [json.loads(b) for b in sources['builds.jsonl'].splitlines()]
    entries = [(i,e) for i,e in enumerate(data) if e["name"]==name]
    need(len(entries)==1, name)
    index, e = entries[0]
    n = 20480+15872
    ref = sources['packets.bin']
    need(len(ref)==n*len(data), group)
    raw, packet = ref[n*index:n*index+20480], ref[n*index+20480:n*(index+1)]
    need(sha(raw)==e['raw'] and sha(packet)==e['trees']['Split'], name+' raw or packet')
    ledger = csv.DictReader(io.StringIO(sources['ledger.csv'].decode()))
    rows = [r for r in ledger if r['name']==name]
    need(len(rows)==e['queries']==544,name+' count')
    calls = []
    for j, r in enumerate(rows,1):
        need(int(r['index'])==j and r['raw']==e['raw'] and r['panel']==e['panel'], name+' pairing')
        calls.append(dict(a=int(r['a']), b=int(r['b']), decision=r['Split_vote'],
            words=[int(t,16) for t in r['Split_actual'].split()], credits=int(r['Split_cost']),
            visits=int(r['Split_visits']), public_reads=int(r['Split_rom']), attempts=int(r['Split_tries']),
            route=r['Split_action'], bits=int(r['Split_bits'])))
    need(len({(x['a'],x['b']) for x in calls})==544, name+' unique')
    build = e['build']['Split']
    return dict(group=group, name=name, index=index, raw=raw.hex(), wire=sha(raw), packet=sha(packet),
                setup=e['charges']['Split'], tails=build['tails'], route=build['route'], calls=calls)

def generate(path):
    need(path.stat().st_size==82582010 and sha(path.read_bytes())==SHA, 'parent archive')
    root = ARCHIVE+'/'
    source_files = {}
    with zipfile.ZipFile(path) as z:
        parent = inventory(z, root, INDEX, 1048)
        for k in SOURCE:
            source_files[k]=z.read(root+k)
        old = z.read(root+'input/archives/Lantern_v2_2.zip')
        need(sha(old)==OLD_SHA, 'inherited arithmetic')
        with zipfile.ZipFile(io.BytesIO(old)) as q:
            inventory(q,'',OLD_INDEX,85)
            for k in ('meter.py','numeric.py'):
                source_files['input/old/'+k]=q.read(k)
        out = {'original/'+k:v for k,v in source_files.items()}
        bound = {}
        subset = []
        for group, names in FIXTURES.items():
            d={}
            for field in ('builds.jsonl','packets.bin','ledger.csv'):
                item = 'records/'+group+'/'+field+'.xz'
                bound[item] = parent[item]
                d[field] = lzma.decompress(z.read(root+item))
            subset.extend(fixture(group,name,d) for name in names)
    blob=canonical(subset)
    out['fixtures.json.xz']=lzma.compress(blob,preset=2)
    out['sources.json']=canonical(dict(archive=SHA, manifest=INDEX, prior=OLD_SHA, prior_manifest=OLD_INDEX,
        originals={k:sha(v) for k,v in source_files.items()}, historical=bound, fixtures_decoded=sha(blob)))
    return out

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    files=generate(args.archive)
    if args.out is not None:
        args.out.mkdir(mode=0o700)
        for k,v in files.items():
            f=args.out/k
            f.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with f.open('xb') as h:
                h.write(v)
            need(f.read_bytes()==v,k)
    else:
        for k,v in files.items():
            b=(HOME/k).read_bytes()
            if k=='fixtures.json.xz':
                need(lzma.decompress(b)==lzma.decompress(v),k)
            else:
                need(b==v,k)
    print('PASS', len(files), 'bound files. Original manifests verified 1048 + 85.')

if __name__=='__main__':
    os.umask(0o077)
    main()
