#!/usr/bin/env python3
"""Lantern zip-local.1: build a separate reader, then test and compare.
Usage: python3 -IBS run.py OLD OUT  (OLD = verified extracted Lantern-rc2-resume.1).
CPU-only Python and Node. No compilation, extraction or model/candidate runs.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import zipfile
import zlib

ROOT_MANIFEST = '1ff2837cc839ee2fd2528cd5113e692f0588e1d2422ff456adccfe95a305c2c0'
FROZEN = '237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47'
NEXT = '762f8cac6fc6a1b645b0451ec467e1b57da443e49d694720dc2349021b4ad770'
ANCHOR = b"  if(!(flags&8))check(l(loc+14)===crc&&l(loc+18)===cs&&l(loc+22)===us,'ZIP local sizes')\n"
# Positions in the already pinned objects table. Expected conventional and escaped counts.
SETS = [('rc1', 1, 78, 0), ('grid', 4, 3, 5), ('review', 6, 3, 28),
        ('418', 9, 12, 0), ('legacy', 11, 3, 40)]


def require(ok, what):
    if not ok:
        raise ValueError(what)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def line(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':')) + '\n').encode()


def put(path, data):
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    require(path.read_bytes() == data, path)


def read(path, pin):
    require(path.is_file() and not path.is_symlink(), path)
    data = path.read_bytes()
    require(sha(data) == pin, path)
    return data


def inventory(b):
    table = {}
    for row in b.decode('utf-8').splitlines():
        match = re.fullmatch(r'([a-f0-9]{64}) [ *](?:\./)?(.+)', row)
        require(match and match[2] not in table, 'bad digest line')
        table[match[2]] = match[1]
    return table


def verify_archives(source, expectations):
    """Independent local-vs-central check on these five exact archives."""
    records, counts = [], {}
    for kind, i, ordinary, extended in SETS:
        spec = expectations['objects'][i]
        name = spec['name']
        b = read(source / name, spec['sha256'])
        require(len(b) == spec['bytes'], name)
        root = name[:-4] + '/' if kind == 'rc1' else ''
        number, end, escaped, total = 0, 0, 0, 0
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            manifest = z.read(root + 'SHA256SUMS')
            table = inventory(manifest)
            expected = expectations['packages'][kind]
            require(len(table) == expected['records'] and sha(manifest) == expected['manifest'], kind)
            table['SHA256SUMS'] = sha(manifest)
            rawdigests = []
            for m in sorted(z.infolist(), key=lambda a: a.header_offset):
                require(m.header_offset == end and m.filename.startswith(root), 'layout')
                pos = end
                signature, v, flags, method, crc, c, u, n, x = struct.unpack_from(
                    '<IHHH4xIIIHH', b, pos)
                require(signature == 0x04034b50 and v == m.extract_version and
                        flags == m.flag_bits == 0 and method == m.compress_type == 8 and
                        crc == m.CRC and b[pos+30:pos+30+n] == m.filename.encode('ascii'), m.filename)
                start = pos + 30 + n
                is64 = c == u == 0xffffffff
                if is64:
                    require(v == 45 and x == 20, 'paired local size layout')
                    tag, ln, u, c = struct.unpack_from('<HHQQ', b, start)
                    require((tag, ln) == (1, 16), 'local ZIP64 extra')
                    escaped += 1
                else:
                    require(v == 20 and x == 0, 'conventional local sizes')
                require((u, c) == (m.file_size, m.compress_size), m.filename)
                end = start + x + c
                raw = z.read(m)
                digest = sha(raw)
                require(len(raw) == u and zlib.crc32(raw) == crc and
                        digest == table.pop(m.filename[len(root):]), 'member data or digest')
                rawdigests.append([m.filename, digest])
                records.append({'archive': kind, 'member': m.filename, 'header_offset': pos,
                                'local_zip64': is64, 'expanded': u, 'compressed': c,
                                'crc32': f'{crc:08x}', 'sha256': digest})
                total += u
                number += 1
            require(not table and end == z.start_dir and total == expected['expanded'] and
                    (number-escaped, escaped) == (ordinary, extended), kind)
        counts[kind] = dict(name=name, sha256=sha(b), conventional=ordinary, local_zip64=escaped,
                            members=number, expanded=total, manifest=sha(manifest),
                            records=number-1, member_map=sha(line(sorted(rawdigests))))
    return records, counts


def fixtures():
    """Small, fully pinned synthetic archives. C and U differ on compressed examples."""
    plain = b'one private calibration row\n' * 4
    tag = lambda field, val: struct.pack('<HH', field, len(val)) + val
    pair = lambda u, c: tag(1, struct.pack('<QQ', u, c))
    # Keep the calibration ZIP hashes independent of the host's compressor.
    stream = {plain: bytes.fromhex('cbcf4b552828ca2c4b2c4955484eccc94c2a4a2cc9cccf5328ca2fe7caa7811c00'),
              b'': bytes.fromhex('0300')}
    for raw, body in stream.items():
        require(zlib.decompress(body, wbits=-15) == raw, 'fixed calibration data')
    deflate = stream.__getitem__
    u, c, escape = len(plain), len(deflate(plain)), 0xffffffff
    require(u != c, 'synthetic data must distinguish size order')
    extra, unrelated = pair(u, c), tag(0xcafe, b'odd')
    tests = []

    def case(label, error=None, data=plain, store=False, local=None, fields=None,
             central=None, version=45, directory_version=45, descriptor=False,
             crc_local=False, crc_body=False, overrun=False):
        payload = data if store else deflate(data)
        sizes = (len(payload), len(data))
        C, U = local or (escape, escape)
        cs, us = central or sizes
        x = pair(sizes[1], sizes[0]) if fields is None else fields
        crc = zlib.crc32(data) ^ int(crc_body)
        flags, method, name = int(descriptor) * 8, 0 if store else 8, b'row'
        lh = struct.pack('<IHHHHHIIIHH', 0x04034b50, version, flags, method, 0, 0,
                         (0 if descriptor else crc) ^ int(crc_local), C, U,
                         len(name), 65535 if overrun else len(x))
        body = lh + name + x + payload
        if descriptor:
            body += struct.pack('<IIII', 0x08074b50, crc, cs, us)
        head = struct.pack('<I6H3I5H2I', 0x02014b50, 45, directory_version, flags,
                           method, 0, 0, crc, cs, us, len(name), 0, 0, 0, 0, 0, 0) + name
        raw = body + head + struct.pack('<I4H2IH', 0x06054b50, 0, 0, 1, 1,
                                        len(head), len(body), 0)
        if error is None:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                require(z.read('row') == data, 'synthetic positive control')
        tests.append(dict(label=label, expected=error or 'ACCEPT', archive=raw.hex(),
                          sha256=sha(raw), member_sha256=sha(data)))

    case('ordinary', local=(c, u), fields=b'', version=20, directory_version=20)
    case('ordinary extra', local=(c, u), fields=unrelated)
    case('ordinary descriptor', local=(0, 0), fields=b'', descriptor=True)
    case('paired DEFLATE')
    case('paired STORE', store=True)
    case('paired empty STORE', store=True, data=b'')
    case('paired empty DEFLATE', data=b'')
    case('paired other fields', fields=unrelated+extra+tag(0xbabe, b''))
    case('missing field', 'ZIP64 local field missing', fields=b'')
    case('wrong tag', 'ZIP64 local field missing', fields=tag(2, extra[4:]))
    case('cut tag', 'ZIP local extra tag', fields=extra[:3])
    case('cut tail', 'ZIP local extra tag', fields=extra+b'\0')
    case('cut field', 'ZIP local extra length', fields=extra[:-1])
    case('extra extends beyond data region', 'ZIP local extra bounds', overrun=True)
    case('duplicate field', 'ZIP64 local field', fields=extra*2)
    case('short payload', 'ZIP64 local field', fields=tag(1, extra[4:12]))
    case('long payload', 'ZIP64 local field', fields=tag(1, extra[4:]+b'\0'))
    case('unadvertised ZIP64', 'ZIP64 local field', local=(c, u))
    case('wrong local version', 'ZIP64 version', version=20)
    case('wrong central version', 'ZIP64 version', directory_version=20)
    case('unsupported ZIP64 streaming', 'ZIP64 streaming unsupported', descriptor=True)
    case('ordinary size mismatch', 'ZIP local sizes', local=(c+1, u), fields=b'')
    case('local CRC', 'ZIP local CRC', crc_local=True)
    case('member CRC', 'ZIP CRC or length row', crc_body=True)
    for j, label in enumerate(('compressed', 'expanded')):
        sizes = [c, u]
        sizes[j] = escape
        case('one escape '+label, 'ZIP64 local partial escape', local=sizes)
        case('unsupported central '+label, 'ZIP64 central sizes unsupported', central=sizes)
    for label, a, b in [('swapped', c, u), ('wrong compressed', u, c+1),
                        ('wrong expanded', u-1, c), ('upper expanded', u+(1<<32), c),
                        ('upper compressed', u, c+(1<<32)), ('wide', (1<<64)-1, c),
                        ('above safe integer', u, c+(1<<56))]:
        case(label, 'ZIP64 local sizes', fields=pair(a, b))
    return tests


# The CLI does not export readZip. Append a test-only caller in memory using Node stdin.
# No receiver file is modified. Independent pins are supplied before decoding.
CALLER = rb"""
{
 const fs=require('node:fs'),path=require('node:path'),items=[],controls=[]
 for(const i of [1,4,6,9,11]){
  const f=FILES[i], b=fs.readFileSync(path.join(process.argv[2],f.name))
  try{
   const {files,total,members}=readZip(b,f)
   const root=i===1?f.name.slice(0,-4)+'/':''
   const m=checkManifest(files,root),rows=Array.from(files,([k,v])=>[k,sha(v)])
   rows.sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0)
   items.push({name:f.name,members,expanded:total,manifest:m.hash,records:m.records,member_map:sha(line(rows))})
  }catch(e){items.push({name:f.name,error:e.message})}
 }
 for(const t of CALIBRATIONS){
  const b=unhex(t.archive)
  let got
  try{
   const r=readZip(b,{name:'case.zip',bytes:b.length,sha:t.sha256})
   got=r.members===1&&sha(r.files.get('row'))===t.member_sha256?'ACCEPT':'wrong body'
  }catch(e){got=e.message}
  controls.push(got)
 }
 process.stdout.write(JSON.stringify({items,controls}))
}
"""


def main(old, out):
    os.umask(0o077)
    out.mkdir(mode=0o700)
    digests = inventory(read(old/'SHA256SUMS', ROOT_MANIFEST))

    def original(k):
        return read(old/k, digests[k])

    source = old/'inputs'
    requirements = json.loads(original('reports/inputs.json'))
    for obj in requirements['objects']:
        k = 'inputs/'+obj['name']
        require(digests[k] == obj['sha256'] and len(original(k)) == obj['bytes'], k)
    oldfile = old/'pinned-intake'/'receiver.cjs'
    frozen = read(oldfile, FROZEN)
    inc = Path(__file__).with_name('local-sizes.js.inc').read_bytes()
    require(frozen.count(ANCHOR) == 1 and frozen.splitlines(True)[800] == ANCHOR, 'anchor')
    updated = frozen.replace(ANCHOR, inc)
    require(sha(updated) == NEXT and updated.replace(inc, ANCHOR) == frozen, 'new version')
    newfile = out/'receiver-zip-local.1.cjs'
    put(newfile, updated)
    records, counts = verify_archives(source, requirements)
    headers = b''.join(map(line, records))
    put(out/'headers.jsonl', headers)
    tests = fixtures()
    cases = b'\nconst CALIBRATIONS='+line(tests)
    env = os.environ.copy()
    for k in ('NODE_OPTIONS', 'NODE_PATH', 'NODE_COMPILE_CACHE', 'NODE_V8_COVERAGE'):
        env.pop(k, None)
    env.update(UV_THREADPOOL_SIZE='1', CUDA_VISIBLE_DEVICES='-1', OMP_NUM_THREADS='1')

    def node(*args, stdin=b'', expect_rejection=False):
        p = subprocess.run(['node', '--v8-pool-size=1', '--single-threaded', *args],
                           input=stdin, capture_output=True, env=env, cwd=out)
        if expect_rejection:
            require(p.returncode == 1 and not p.stdout and
                    b'\nError: ZIP local sizes\n' in p.stderr, 'unexpected frozen result')
            return {'expected_rejection': 'ZIP local sizes', 'exit': p.returncode}
        require(p.returncode == 0, p.stderr[-2000:])
        return json.loads(p.stdout)

    rows, results = [], {}
    baseline = json.loads(original('reports/frozen-compare.json'))
    for name, script, pin in [('frozen', oldfile, FROZEN), ('zip-local.1', newfile, NEXT)]:
        is_old = name == 'frozen'
        src = read(script, pin)
        probe = node('--input-type=commonjs', '-', source, stdin=src+cases+CALLER)
        require(len(probe['items']) == len(SETS), 'source count')
        for (kind, _, _, n), item in zip(SETS, probe['items']):
            prev = counts[kind]
            if is_old and n:
                require(item == {'name': prev['name'], 'error': 'ZIP local sizes'}, 'old failure')
            else:
                require(item == {k: prev[k] for k in ('name', 'members', 'expanded', 'manifest',
                                                       'records', 'member_map')}, 'digest cross-check')
            prev[name] = item.get('error', 'ACCEPT')
        require(len(probe['controls']) == len(tests), 'control count')
        for t, got in zip(tests, probe['controls']):
            if is_old:
                rows.append({k: t[k] for k in ('label', 'sha256', 'expected')} | {'frozen': got})
            else:
                require(t['expected'] == got, f"{t['label']}: {got}")
                t['observed'] = got
        all_sources = node(script, 'sources', source, expect_rejection=is_old)
        if not is_old:
            require(all_sources['baseline'] == baseline['baseline'] and
                    all_sources['checkpoint'] == {'hash': requirements['checkpoint_3']['manifest'],
                                                  'records': 7}, 'sources baseline')
            other = all_sources['other']
            require(set(other) == {v['name'] for k, v in counts.items() if k != 'rc1'},
                    'supplements')
            for k, group in counts.items():
                if k != 'rc1':
                    entry = other[group['name']]
                    require(entry['state'] == 'PINNED' and entry['members'] == group['members']
                            and entry['expanded'] == group['expanded'], k)
            require(other[counts['grid']['name']]['frozen_input_stream'] == ['payload/inputs.dat']
                    and other[counts['418']['name']]['header'] == 'MATCH'
                    and other[counts['legacy']['name']]['calls'] == 180, 'source details')
        final = out/(name+'-compare')
        comparison = node(script, 'compare', source, final)
        require(comparison == baseline, 'baseline disagreement')
        files = ('results.jsonl', 'comparison.json', 'SHA256SUMS')
        require(set(p.name for p in final.iterdir()) == set(files), 'comparison files')
        for filename in files:
            require((final/filename).read_bytes() == original('original-scores/'+filename), filename)
        qa = node(script, 'selftest')
        require(qa == json.loads(original('reports/rc2-selftest.json')) and qa['tests'] == 192,
                'selftests')
        results[name] = dict(sha256=pin, sources=all_sources, tests=qa['tests'],
                             compare_byte_identical={f: digests['original-scores/'+f] for f in files})
    for row, t in zip(rows, tests):
        row['zip-local.1'] = t['observed']
    for k, digest in digests.items():
        if k.startswith(('inputs/', 'pinned-intake/receiver.cjs', 'original-scores/')):
            read(old/k, digest)
    read(newfile, NEXT)
    accepted = sum(r['expected'] == 'ACCEPT' for r in rows)
    totals = dict(archives=len(SETS), members=len(records), internal_hashes=len(records)-len(SETS),
                  conventional=sum(x['conventional'] for x in counts.values()),
                  local_zip64=sum(x['local_zip64'] for x in counts.values()),
                  positive_controls=accepted, expected_rejections=len(tests)-accepted,
                  compare_rows=len((out/'zip-local.1-compare'/'results.jsonl').read_bytes().splitlines()))
    require(totals['compare_rows'] == 3708, 'compare count')
    report = dict(version='zip-local.1', parent_manifest_sha256=ROOT_MANIFEST,
                  header_ledger_sha256=sha(headers), archives=counts, results=results,
                  controls=rows, totals=totals,
                  scope='Local sizes only. No candidate columns. Real V72 HOLD.')
    put(out/'report.json', (json.dumps(report, sort_keys=True, indent=2)+'\n').encode())
    print(json.dumps(totals, sort_keys=True))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: python3 -IBS run.py OLD OUT')
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).absolute())
