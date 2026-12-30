'use strict'
// Independent implementation from sealed tables. No calls to the receiver or Python.
const fs = require('node:fs')
const path = require('node:path')
const {createHash} = require('node:crypto')
const equal = require('node:assert/strict').deepStrictEqual
const [old, generated] = process.argv.slice(2)
const sha = data => createHash('sha256').update(data).digest('hex')
const J = x => JSON.stringify(x, (_,v) => v && typeof v === 'object' && !Array.isArray(v)
  ? Object.fromEntries(Object.keys(v).sort().map(k => [k,v[k]])) : v)
const tag = (k,v) => sha('lantern/rc2/'+k+'\n'+J(v)+'\n')
const outer = (k,v) => tag('acquisition/1/'+k,v)
function read(name, hash) {
  const b = fs.readFileSync(path.join(old,name))
  equal(sha(b),hash)
  return b.toString('ascii').trimEnd().split('\n').map(x => JSON.parse(x))
}
const baseline = read('original-scores/results.jsonl','62bce52bbd839be201373f638669c7b785dc5df1d363b72f7ffabff48098dd4d')
const records = read('raw-evidence/raw-results.jsonl','825dd6f74f15dd2efeb09f78e2e4ab42e82c5664c2ad23a91e7ad01f173e471b')
const frames = read('pinned-intake/FRAME-IDENTITIES.jsonl','579401056fee3ad4100d21319cb921ab8b6d69ad71da97353766d59e5133b6cf')
const [sample] = read('pinned-intake/examples.json','bc545687e28984f0b800bf7895bfe728f53cf9198aeeca6762e29e1d261ac89b')
const report = JSON.parse(fs.readFileSync(path.join(generated,'scope-report.json'),'ascii'))
const demo = fs.readFileSync(path.join(generated,'example-28.jsonl'),'ascii')
const candidate = sample.bundle, origin = 'synthetic-archive-replay'
const seq = {WIRE:createHash('sha256'),PUBLIC_STORE:createHash('sha256')}
const keys = new Set(), slots = new Set(), examples = []
function verify(physical, acquisition, simulation) {
  const i = physical.index, reference_wire = frames[i].wire_sha256
  const header = {v:1,acquisition,origin,reference_wire,physical,candidate}
  const members = records.slice(6*i,6*i+6).map((rec,j) => {
    const row = baseline[6*i+j].archived407
    const {format,fallback,route:engine_path,raw:raw_row_sha256} = row
    equal([i,physical.stored,format,fallback], rec.key)
    equal(raw_row_sha256, rec.capture_row_sha256)
    const req = {v:2,suite:sample.observations[0].req.suite,...physical,format,fallback,candidate}
    const k = tag('request', req)
    const budget = Object.fromEntries(['repr','weight','progress','arith','output','pre']
      .map((name,n) => [name, rec.bound_f64le.slice(16*n,16*(n+1))]))
    const answer = {status:rec.delivered?'RETURNED':'REFUSED',route:engine_path,
      nominal:rec.nominal_f64le,final:rec.exact_requested_reencoding,round:null,
      budget,weights:null,progressive:null}
    const body = tag('answer',{k,answer})
    const slot = outer('slot',{acquisition,k})
    const observation = outer('observed',{slot,body,origin,raw_row_sha256})
    if (simulation === acquisition) { keys.add(k); slots.add(slot) }
    return {format,fallback,k,engine_path,slot,body,origin,raw_row_sha256,observation}
  })
  const synthetic_proof_ascii = J({kind:'synthetic-control',index:i,raw:members.map(r=>r.raw_row_sha256)})+'\n'
  const association = {header,members,proof_sha256:sha(synthetic_proof_ascii)}
  const test_pin = outer('association',association)
  if (simulation === acquisition) seq[acquisition].update(Buffer.from(test_pin,'hex'))
  if (i===28) examples.push({simulation,association,test_pin,synthetic_proof_ascii})
}
for (const f of frames) {
  const physical = {index:f.index,stored:f.stored_sha256,query:f.query_sha256,codec:'rc1-native',
                    packets:f.packets,wire:f.wire_sha256}
  for (const route of Object.keys(seq)) verify(physical,route,route)
}
const r = sample.observations[0].req
verify({index:r.index,stored:r.stored,query:r.query,codec:r.codec,packets:r.packets,wire:r.wire},
       'PUBLIC_STORE','PUBLIC_STORE_TRANSFORMED')
equal(examples.map(e=>J(e)+'\n').join(''),demo)
equal([frames.length,keys.size,slots.size],[618,3708,7416])
const verified = {}
for (const [name,hash] of Object.entries(seq)) {
  verified[name] = hash.digest('hex')
  equal(verified[name],report.simulations[name].sequence_sha256)
}
process.stdout.write(JSON.stringify({scope:'Synthetic sidecar cross-check from frozen tables',
  scoped_slots:slots.size,inner_requests:keys.size,sequence_sha256:verified,example_28_sha256:sha(demo),
  alternate_layout_scope:'kv8 at index 28 only',native_credit:'HOLD'},null,2)+'\n')

