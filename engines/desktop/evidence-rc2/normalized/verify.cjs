'use strict'
// Exercise the pinned rc2 numerical checks in process on newly constructed synthetic controls.
// No native, producer or archive-supplied programs. Only the identified local JS referee is used.
const fs=require('node:fs'), pt=require('node:path'), hp=require('node:crypto'), assert=require('node:assert/strict')
const pins={'pinned-intake/receiver.cjs':'237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47',
            'profiles-1093.json':'6e408f68d202e4e5a5bb85287ba98dda3ba22e85ed108d33c63187297fd76052',
            'proposal-1093.jsonl':'86e40169a7fa154b7abc02d67b0ec88396279048282ca3a73e91874999e31a03'}
const [old,proposal,out]=process.argv.slice(2)
assert(old&&proposal&&out&&process.argv.length===5,'usage: node verify.cjs OLD PROPOSAL NEW_OUT')
process.umask(0o077)
function sha(x){return hp.createHash('sha256').update(x).digest('hex')}
function read(n){
  let p=pt.join(n.includes('/')?old:proposal,n)
  assert(fs.lstatSync(p).isFile())
  let b=fs.readFileSync(p);assert.equal(sha(b),pins[n])
  return b.toString('ascii')
}
const src=read('pinned-intake/receiver.cjs')
const exportNames='grid,verifyInput,inputRow,request,testBundle,seal,pinRow,observe,adjudicate,gate,pack,axisVec,getQ,hex,refuse,feasible,rat,clone,roundBits'
const make=require('node:vm').compileFunction(src+'\nreturn {'+exportNames+'}\n',['require','module'])
const R=make(s=>{assert.equal(s,'node:crypto');return hp},undefined)
const profiles=JSON.parse(read('profiles-1093.json')),plans=read('proposal-1093.jsonl').trimEnd().split('\n').map(x=>JSON.parse(x))
assert.equal(profiles.bits,1093);assert.equal(profiles.encoding,'uq2304.1093')
assert.equal(plans.length,618)
fs.mkdirSync(out,{mode:0o700})
function emit(k,s){const path=pt.join(out,k);fs.writeFileSync(path,s,{flag:'wx',mode:0o600});assert.equal(fs.readFileSync(path,'utf8'),s)}
const Q=1n<<1093n,grid=R.grid(),z='0000000000000000',c=R.testBundle()
const controls=[],count={deliveries:0,withheld:0,all_numerical_and_center_unit:0,native_observations:0,native_proofs:0}
const perKey=['index,format,fallback,stored,k,body,nominal_sha256,final_sha256,accuracy,mass,all_numerical,proof,full']
const residue=[]
const until=(v,d)=>(v+d-1n)/d
function fixed(a){
  let v=BigInt(a)
  assert(v>=0n&&v<=Q)
  return Buffer.from(v.toString(16).padStart(576,'0'),'hex').reverse().toString('hex')
}
function checkControl(label,exc){assert(exc,label);controls.push(label)}
function answer(f,t,mode,w){
  const m=t.modes[mode]
  if(!m.deliver)return R.refuse()
  const nominal=R.hex(R.pack(R.axisVec(f.axis,R.getQ(t.h)),'FP64')),final=R.hex(R.pack(R.axisVec(f.axis,R.getQ(m.z)),mode))
  const budget={repr:z,weight:t.weight,progress:z,arith:t.arith,pre:t.pre,output:m.output}
  return {status:'RETURNED',route:'synthetic',nominal,final,round:{kind:'exact',factor:'1/1',pre:null},budget,weights:w,progressive:'stored'}
}
function judge(f,req,a){
  const o=R.seal(req,a)
  return [R.adjudicate(f,req,o,R.pinRow(o)),o]
}
function blockedCell(f,k){
  // Fixture uses amplitude 2^20 and 131 identical zero-valued winners.
  // Bound the exact tail numerator by adjacent binary64 midpoints. Relax both ties.
  assert.equal(f.s.amplitude,'1048576/1')
  const word=R.roundBits(f.target[0],'FP64')
  assert.equal(word,R.roundBits(f.target[1],'FP64'))
  const e=Number(word>>52n)-1023
  const q=(1n<<52n)+(word&((1n<<52n)-1n))
  assert(q>(1n<<52n)&&e>=-1022)
  const t=k+e-52-20-1
  const a=2n*q-1n,b=a+2n
  const lo=t<0?until(a,1n<<BigInt(-t)):a<<BigInt(t)
  const hi=t<0?b>>BigInt(-t):b<<BigInt(t)
  const first=lo+(((1n<<BigInt(k))-lo)%131n)
  assert(first>hi,'expected empty grid cell')
  residue.push({fixture:f.index,rejected_fraction_bits:k,closed:[String(lo),String(hi)],first_residue:String(first)})
}
for(const f of grid.rows){
  const t=plans[f.index],p=profiles.groups[t.profile]
  assert.equal(t.index,f.index);assert.equal(t.stored,f.info.stored_sha256);assert.equal(t.axis,f.axis)
  assert.equal(t.profile,f.s.family==='max'?'max'+f.s.m:f.s.gap)
  const max=p.winner.map(fixed),rest=p.tail.map(fixed)
  const m=BigInt(p.m);assert(m*BigInt(p.winner[0])+(132n-m)*BigInt(p.tail[0])===Q)
  assert(BigInt(p.winner[0])>0n&&BigInt(p.tail[0])>0n)
  const w={encoding:profiles.encoding,entries:f.tags.map(tag=>tag==='max'||tag==='other'?max:rest)}
  const ip=R.verifyInput(f,R.inputRow(f))
  if(f.index===64)blockedCell(f,1092)
  if(f.index===77)blockedCell(f,1086)
  if(f.index===90)blockedCell(f,1087)
  // Direct independent oracle. All nominal magnitudes, including withheld frames, match.
  const j=R.roundBits(f.target[0],'FP64'),jj=R.roundBits(f.target[1],'FP64')
  assert.equal(j,jj)
  if(j!==(1n<<63n))assert.equal(R.roundBits(R.getQ(t.h),'FP64'),j)
  else assert.equal(R.getQ(t.h)[0],0n) // zero sign intentionally absent for inapplicable plans
  for (const fmt of ['FP64','FP32','BF16']){
    const a=answer(f,t,fmt,w),ok=a.status==='RETURNED'
    assert.equal(R.feasible(f.target,fmt),ok?'PASS':'FAIL')
    if(ok){
      const xl=R.hex(R.pack(R.axisVec(f.axis,f.target[0]),fmt))
      const xh=R.hex(R.pack(R.axisVec(f.axis,f.target[1]),fmt))
      assert.equal(a.final,xl);assert.equal(a.final,xh)
    }
    for(const fb of [true,false]){
      const req=R.request(ip,fmt,fb,c)
      const [r,o]=judge(f,req,a)
      if(ok){
        assert.equal(r.full,'HOLD')
        for(const k of R.gate)assert.equal(r[k],k==='proof'?'HOLD':'PASS',f.index+'/'+fmt+'/'+k)
        assert.equal(r.w_center_unit,'PASS');assert.equal(r.center_sum,'1/1')
        count.deliveries++;count.all_numerical_and_center_unit++
      } else {
        assert.equal(r.full,'NO_DELIVERY');assert.equal(r.outcome,'R');count.withheld++
      }
      perKey.push([f.index,fmt,Number(fb),t.stored,o.k,o.body,ok?sha(Buffer.from(a.nominal,'hex')):'',ok?sha(Buffer.from(a.final,'hex')):'',r.accuracy,r.w_center_unit||'NA',ok?'PASS':'NA',r.proof,r.full].join(','))
      if(f.index===28&&fmt==='FP64'&&!fb){
        const test=R.observe(req,a)
        checkControl('explicit synthetic proof supported',R.adjudicate(f,req,test.rec,test.anchor,test.trace).full==='PASS')
        checkControl('absent trace stays on hold',R.adjudicate(f,req,test.rec,test.anchor).full==='HOLD')
        let wrong=R.clone(a)
        wrong.final=wrong.final.slice(0,-16)+'000000000000f03f'
        let c1=judge(f,req,wrong)[0]
        checkControl('wrong final coordinate independently fails',c1.accuracy==='FAIL'&&c1.rounding==='FAIL'&&c1.full==='FAIL')
        wrong=R.clone(a)
        let j=f.tags.findIndex(x=>x!=='max')
        wrong.weights.entries[j][0]=fixed(0)
        let c2=judge(f,req,wrong)[0]
        checkControl('one fixed-grid unit removed is diagnosed',c2.w_center_unit==='FAIL')
        const line=R.clone(test.rec);line.witness.method='changed method'
        checkControl('wrong proof association fails',R.adjudicate(f,req,line,test.anchor,test.trace).proof==='FAIL')
      }
    }
  }
}
assert.equal(count.deliveries,2748);assert.equal(count.withheld,960);assert.equal(perKey.length,3709)
const body=perKey.join('\n')+'\n'
emit('normalized-keys.csv',body)
emit('frozen.json',JSON.stringify({scope:'Synthetic construct only. Proof deliberately absent except for a separate positive control. No native credit.',pins,count,controls,residue,
 keys_sha256:sha(body),fixture: grid.summary},null,2)+'\n')
console.log(JSON.stringify({count,controls,residue}))
