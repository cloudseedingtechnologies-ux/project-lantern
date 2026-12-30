'use strict'
// Synthetic-only substitution audit. No candidate loader, trace, observer, or proof.
process.umask(0o077)
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const assert = require('node:assert/strict')
const [parent, model, output] = process.argv.slice(2)
assert(process.argv.length === 5 && output, 'usage: node cross.cjs PARENT_DIR MODEL_DIR NEW_OUT')
const pins = {
  'pinned-intake/receiver.cjs': '237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47',
  'mass-summary.json': '54becee77f6de4e248d3d63c1101de603e354dd3b808f4cadbfde17789d6d0bf',
  'scaled-weights.json': 'f0a0248f438a9485f938b2631f13c6e3f76f7a30201ad65ec8dc19005848317d',
  'model-frames.jsonl': 'ec4af3f67ab02519a2344343631033977dadd1f21b886a12e3c76aa222245d5d'
}
function load(name) {
  const file = path.join(name.includes('/') ? parent : model, name)
  assert(fs.lstatSync(file).isFile(), file)
  const buf = fs.readFileSync(file)
  assert.equal(crypto.createHash('sha256').update(buf).digest('hex'), pins[name], name)
  return buf.toString('utf8')
}
const source = load('pinned-intake/receiver.cjs')
const classes = JSON.parse(load('scaled-weights.json')).classes
const projected = JSON.parse(load('mass-summary.json')).projection_hex
const frames = load('model-frames.jsonl').trimEnd().split('\n').map(x => JSON.parse(x))
assert.deepEqual(Object.keys(classes), Object.keys(projected))
assert.equal(frames.length, 618)
fs.mkdirSync(output, {mode:0o700})
function emit(name, data) {
  fs.writeFileSync(path.join(output, name), data, {flag:'wx', mode:0o600})
}

// Evaluate only the pinned receiver. The appended return exposes lexical helpers in memory.
const exportsList = 'grid,inputRow,verifyInput,request,testBundle,seal,pinRow,adjudicate,weights,pack,decode,axisVec,getQ,hex,gate'
const receiver = require('node:vm').compileFunction(source + '\nreturn {' + exportsList + '}\n', ['require','module'])
const rc = receiver(name => { assert.equal(name, 'node:crypto'); return crypto }, undefined)
const {rows, summary} = rc.grid()
const modes = ['FP64', 'FP32', 'BF16']
const variants = ['sequential', 'grouped']
const zero = '0000000000000000'
const wire = x => Buffer.from(x, 'hex').reverse().toString('hex')
const word = x => rc.getQ(wire(x))
const ok = x => x ? 'PASS' : 'FAIL'
const abs = x => x < 0n ? -x : x

// Integer units are 2^-1074 for binary64, 2^-133 for BF16 and 2^-1207 for a product.
function units(bits, frac, width) {
  const sign = bits >> (frac+width)
  const e = (bits >> frac) & ((1n << width)-1n)
  assert(e < (1n << width)-1n)
  const mant = (bits & ((1n << frac)-1n)) + (e ? 1n << frac : 0n)
  return (sign ? -mant : mant) << (e ? e-1n : 0n)
}
const d = x => units(BigInt('0x'+x),52n,11n)
const product = x => d(x) << 133n
function dyadic(n, bits) {
  if (!n) return '0'
  while (bits > 0 && !(n&1n)) { n >>= 1n; --bits }
  return bits ? n + '/' + (1n << BigInt(bits)) : String(n)
}
function physical(f) {
  const view = Buffer.from(f.bf)
  const read = (row, col) => units(BigInt(view.readUInt16LE(128*row + 2*col)),7n,8n)
  const query = Array.from({length:64}, (_,j) => read(0,j))
  const scores = [], values = []
  for (let i = 0; i < 132; ++i) {
    let score = 0n
    for (let j = 0; j < 64; ++j) {
      if (query[j]) score += query[j]*read(i+1,j)
      if (j !== f.axis) assert.equal(read(i+133,j),0n)
    }
    scores.push(score)
    values.push(read(i+133,f.axis))
  }
  const top = scores.reduce((a,b) => a>b ? a : b)
  return scores.map((s,i) => [dyadic(top-s,266), values[i]])
}
// Compare [c-e,c+e] with the receiver's open target interval or exact point.
// Equality at a distinct exterior endpoint gives disjointness.
function targetTest([[a,b],[u,v]], c, e, shift = 0) {
  const unit = 1n << BigInt(1207+shift)
  const lo = c-e, hi = c+e
  if (lo*b <= a*unit && hi*v >= u*unit) return 'PASS'
  if (hi*b <= a*unit || lo*v >= u*unit) return 'FAIL'
  return 'HOLD'
}
const depth = 94548
function substitute(f, layout, y) {
  const keys = new Map(y.weight_keys.map(([g,n,k]) => [g,{k,n}]))
  assert.equal(keys.size, y.weight_keys.length)
  const seen = new Map()
  let stored=0n, radius=0n, scaled=0n, scaledRadius=0n, mass=0n
  const tuples = layout.map(([g,v]) => {
    const key = keys.get(g)
    const t = classes[key.k], p = projected[key.k]
    assert.equal(t.gap,g)
    assert.equal(t.denominator_low_hex,y.L)
    assert.equal(t.denominator_high_hex,y.H)
    assert.equal(t.maxima,keys.get('0').n)
    seen.set(g, (seen.get(g) || 0)+1)
    const shift = BigInt(depth+t.scale_pow2)
    assert(shift>=0n)
    scaled += (d(t.mid_hex)*v) << shift
    scaledRadius += (d(t.radius_hex)*abs(v)) << shift
    stored += d(p.mid)*v
    radius += d(p.radius)*abs(v)
    mass += d(p.mid)
    return [p.mid,p.lower,p.upper,p.radius].map(wire)
  })
  for (const [g,{n}] of keys) assert.equal(seen.get(g),n)
  const bw=product(y.bw), bar=product(y.bar), h=product(y.h)
  assert.equal(targetTest(f.target, scaled, bw << BigInt(depth), depth),'PASS')
  assert(abs(scaled - (h << BigInt(depth))) <= (bar << BigInt(depth)))
  assert(scaledRadius <= (bw << BigInt(depth)))
  const weights = {encoding:'fp64-interval',entries:tuples}
  const radiusOnly = {encoding:'fp64-radius',entries:tuples.map(([c,,,r]) => [c,r])}
  const flags = rc.weights(f, weights).flags
  assert.deepEqual(rc.weights(f, radiusOnly).flags,flags)
  for (const k of ['w_repr','w_order','w_contains','w_radius','w_feasible']) assert.equal(flags[k],'PASS',k)
  assert.equal(flags.w_center_unit, ok(mass === (1n << 1074n)))
  return {weights, link2:targetTest(f.target, stored, bw), link4:ok(abs(stored-h)<=bar),
          radius_sum:ok(radius<=bw), w_center_unit:flags.w_center_unit, delta:abs(stored-h)}
}

const bundle = rc.testBundle()
function makeAnswer(f, y, mode, weights) {
  const m = y.modes[mode]
  const z = word(m.counterfactual_z_hex)
  const final = rc.pack(rc.axisVec(f.axis,z),mode)
  assert.deepEqual(rc.decode(final,mode,64)[f.axis],z)
  const budget = {repr:zero, weight:wire(y.bw), progress:zero, arith:wire(y.bar),
                  output:wire(m.output_charge), pre:wire(y.pre)}
  return {status:'RETURNED',route:'synthetic',nominal:rc.hex(rc.pack(rc.axisVec(f.axis,word(y.h)),'FP64')),
          final:rc.hex(final),round:{kind:'exact',factor:'1/1',pre:null},
          budget,weights,progressive:'stored'}
}
function score(f, input, mode, answer) {
  const req = rc.request(input,mode,false,bundle)
  const record = rc.seal(req,answer)
  const s = rc.adjudicate(f,req,record,rc.pinRow(record))
  assert.equal(s.proof,'HOLD')
  return s
}
const controls = []
function checkControl(name, x) { assert(x,name); controls.push(name) }
const byIndex = rows.map(f => ({layout:physical(f), input:rc.verifyInput(f,rc.inputRow(f))}))
const details = ['variant,index,family,maxima_or_gap,layout,axis,link2,link4,public_radius_sum_fits_bw,exact_unit_mass,FP64,FP32,BF16']
const result = {scope:'Synthetic arithmetic only. No native observation, trace, proof or acquisition credit.',
                pins,grid_identity:summary,controls}
const joint = Object.fromEntries(modes.map(m => [m,{}]))
for (const variant of variants) {
  const tally = result[variant] = {all_frames:{}, modes:{}, examples:[], link4_fail_by_group:{}}
  const fresh = () => ({tested:0,link2_fail:0,link4_fail:0,both_fail:0,max_link4_fail:0,tail_link4_fail:0,
                         public_radius_sum_exceeds_bw:0,exact_unit_mass:0,both_links_pass:0})
  tally.all_frames = fresh()
  for (const m of modes) tally.modes[m] = fresh()
  function count(t,s,f) {
    const two = s.link2==='FAIL', four = s.link4==='FAIL'
    t.tested++
    t.link2_fail+=+two
    t.link4_fail+=+four
    t.both_fail+=+(two&&four)
    t.both_links_pass+=+(!two&&!four)
    t[f.s.family+'_link4_fail']+=+four
    t.public_radius_sum_exceeds_bw+=+(s.radius_sum==='FAIL')
    t.exact_unit_mass+=+(s.w_center_unit==='PASS')
  }
  for (const f of rows) {
    const i=f.index, frame=frames[i], y=frame[variant]
    assert.equal(frame.index,i)
    assert.equal(frame.axis,f.axis)
    const {layout,input}=byIndex[i]
    const s=substitute(f,layout,y)
    assert(![s.link2,s.link4].includes('HOLD'))
    count(tally.all_frames,s,f)
    const label = f.s.family==='max' ? String(f.s.m) : f.s.gap.replace(/\/1$/,'')
    if (s.link4==='FAIL') {
      const k = f.s.family==='max' ? 'm'+label+'_'+f.s.layout : 'tail_'+label
      const counts = tally.link4_fail_by_group[k] ??= {total:0,also_fail_link2:0}
      counts.total++
      if (s.link2==='FAIL') counts.also_fail_link2++
    }
    const statuses = modes.map(mode => {
      const m = y.modes[mode]
      assert.equal(m.would_pass,m.counterfactual_z_hex!==null)
      if (!m.would_pass) return 'WITHHELD'
      const answer = makeAnswer(f,y,mode,s.weights)
      const check = a => score(f,input,mode,a)
      const r = check(answer)
      for (const k of rc.gate) {
        const expected = k==='proof' ? 'HOLD' : (k==='link2'||k==='link4') ? s[k] : 'PASS'
        assert.equal(r[k],expected,[variant,i,mode,k].join('/'))
      }
      assert.equal(r.w_center_unit,s.w_center_unit)
      const pass = s.link2==='PASS' && s.link4==='PASS'
      assert.equal(r.full,pass?'HOLD':'FAIL')
      count(tally.modes[mode],s,f)
      if (variant==='sequential' && i===0 && mode==='FP32') {
        checkControl('positive arithmetic and absent proof', pass && r.full==='HOLD')
        const stale=structuredClone(answer)
        stale.budget.output=zero
        const changed=check(stale)
        checkControl('zeroed output budget',changed.accuracy==='PASS' && changed.output_charge==='FAIL')
        const bad=structuredClone(answer)
        bad.weights.entries[2]=[zero,zero,zero,zero]
        const damaged=check(bad)
        checkControl('collapsed tiny interval',damaged.w_feasible==='PASS' && damaged.w_contains==='FAIL' && damaged.w_radius==='FAIL')
      }
      if (mode==='FP64' && [0,64,135].includes(i)) {
        const sample = {index:i, nominal_hex:y.h, weight_budget_hex:y.bw, arithmetic_budget_hex:y.bar,
                        public_dot_delta: s.delta === (1n<<1155n) ? '1 * 2^-52' : String(s.delta >> 133n)+' * 2^-1074',link2:s.link2,link4:s.link4}
        assert.equal((s.delta >> 133n) << 133n,s.delta)
        tally.examples.push(sample)
      }
      return ok(pass)
    })
    if (variant==='sequential') byIndex[i].statuses=statuses
    else statuses.forEach((status,j) => {
      const counts = joint[modes[j]], before=byIndex[i].statuses[j]
      assert.equal(before==='WITHHELD',status==='WITHHELD')
      const k=before+'_to_'+status
      counts[k]=(counts[k]||0)+1
    })
    details.push([variant,i,f.s.family,label,f.s.layout,f.axis,s.link2,s.link4,s.radius_sum,s.w_center_unit,...statuses].join(','))
  }
}
result.joint_sequential_to_grouped=joint
result.verified_frames_per_variant = {
  exact_scaled_center_link2_and_link4_pass:rows.length, scaled_radius_sum_fits_bw:rows.length,
  public_weight_checks_pass_both_encodings:rows.length, integer_vs_frozen_link_disagreements_on_modeled_returns:0
}
emit('links.csv',details.join('\n')+'\n')
emit('summary.json',JSON.stringify(result,null,2)+'\n')

