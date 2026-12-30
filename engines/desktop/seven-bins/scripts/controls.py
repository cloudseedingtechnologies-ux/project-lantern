"""Numerical controls. Standalone, synthetic and outside both development and blind totals."""
from pathlib import Path
import sys,json,os,hashlib,random,copy,math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from intake import need,save,dump,sha
from judge_final import ALL,verify,weights
from truth import get,pin,ref,js
import stream,wide,judge,final_trial
K=1600
S=1<<4800
def flatten(x):
    return sum(y<<(K*i) for i,y in enumerate(reversed(x)))
def triple(x):
    k=(1<<K)-1
    return x>>(K*2),(x>>K)&k,x&k

def boundary():
    # Each doubled proxy midpoint has integral slack. Vary the sign, both limbs,
    # guard threshold, exponent boundary, underflow and exact-even direction.
    g=1<<189
    counts=0
    for sign in (-1,1):
        for i in range(0x3f80):
            m=(ref.POS[i]+ref.POS[i+1])*sign
            for diff in (-(1<<3201),-(1<<1601),-g-2,-g,-2,0,2,g,g+2,1<<1601,1<<3201):
                q=(S*m+diff)//2
                a,proof,mid=wide.rounding(triple(q),triple(S),1,0)
                exact=ref.nearest_index(q,S)
                need(a==exact and mid==m and proof==(abs(diff)>g),"midpoint")
                counts+=1
    return counts

def algebra(img):
    r=random.Random(720330)
    ticks=[0,1,-1,16,-17,1<<149,-(1<<149),(1<<149)-1,7<<145]
    ticks+=[r.randrange(-(1<<149),1+(1<<149)) for _ in range(120)]
    for t in ticks:
        need(tuple(flatten(y) for y in wide.powers(t,img))==weights(t),"weight recurrence")
    for _ in range(2048):
        a=r.randrange(1<<4818)
        b=r.randrange(1<<4802)
        split=lambda n:divmod(n,1<<2400)
        need(wide.mult(split(a),split(b))==split(a*b//S),"digit convolution")
        v=[r.randrange(-(1<<293),1+(1<<293)) for _ in range(8)]
        a,b=wide.packs(v)
        need(all(a[i]==v[2*i]+(v[2*i+1]<<600) and b[i]==v[2*i]+(v[2*i+1]<<1200) for i in range(4)),"packing")
    # Full-scale stored masses at both physical endpoints also test all signed packed digits.
    extremes=0
    for n in (1,65536):
        for w in (0,1,127,128,255,256,0x3f7f,0x3f80):
            for t in (-wide.A,0,wide.A):
                words=[w|((i&1)<<15) for i in range(64)]
                z=wide.decide(stream.build([[0,6,words,n]]),t,img)
                need(z[0]==tuple(words if w else [0]*64) and z[1]=="YES","endpoints")
                extremes+=1
    return dict(full_exp=len(ticks),products=2048,packings=2048,extremes=extremes)

def bad_inputs(img):
    values=[0]*64
    bad=[[],[[0,0,values,0]],[[0,7,values,1]],[[0,0,values,65536],[0,6,values,1]],[[0,1,values[:63],1]],
         [[-145,0,values,1]],[[0,6,[0x7fc1]+values[1:],1]],[[0,6,[0x3f81]+values[1:],1]],[[0,0,values,True]]]
    reasons=[]
    for seq in bad:
        try:stream.build(seq)
        except ValueError as e:reasons.append(str(e))
        else:raise AssertionError("illegal rows")
    for t in (wide.A+1,-wide.A-1,True,1.5):
        try:wide.powers(t,img)
        except ArithmeticError:reasons.append("illegal tick")
        else:raise AssertionError("illegal query")
    for changed in (img[:-1],img[:50]+bytes([img[50]^1])+img[51:],bytes([0])*len(img)):
        try:need(changed==wide.provision(),"intake ROM pin")
        except ValueError as ex:reasons.append(str(ex))
        else:raise AssertionError("accepted invalid image")
    return reasons

def audit_mutations(rec,truth,raw):
    out={}
    def judge_one(row):
        m=judge.assess(rec,truth,row,ALL,verify)
        for e in m.values():
            need(e["contained"] and not any(e[t] for t in ("wrong_yes","wrong_no","wrong_guard","wrong_sign")),"independent proof")
    judge_one(raw)
    for name in ("word 64","vote","polynomial","empty proof","absent method","pairing","shift exponent",
                 "lower bound","upper bound","reversed","wrong sign","route","penalty","nearest","missing proof tag"):
        bad=copy.deepcopy(raw)
        a=bad[1]["wide"]
        if name=="word 64":a[0]=a[0][:-4]+format(int(a[0][-4:],16)^1,"04x")
        elif name=="vote":a[1]="NO" if a[1]=="YES" else "YES"
        elif name=="polynomial":a[6]="f"*64
        elif name=="empty proof":a[6]=None
        elif name=="absent method":del bad[1]["wide"]
        elif name=="pairing":bad[0]="e"*64
        elif name=="shift exponent":a[7]-=1
        elif name=="lower bound":a[4]-=1
        elif name=="upper bound":a[5]+=1
        elif name=="reversed":a[4]=a[5]+1
        elif name=="wrong sign":a[2]="POS" if a[2]!="POS" else "NEG"
        elif name=="route":a[8]="foo"
        elif name=="penalty":a[9]+=1
        elif name=="nearest":a[3]^=1
        elif name=="missing proof tag":a.pop()
        try:judge_one(bad)
        except ValueError as ex:out[name]=str(ex)
        else:raise AssertionError("accepted mutation "+name)
    return out

def transforms(panels,img):
    digest=hashlib.sha256()
    families={}
    count=0
    controls=None
    for path in panels:
        pin(path/"RAW")
        pin(path/"truth.sha256")
        used=set()
        with (path/"inputs.jsonl").open("rb") as inputs,(path/"raw.jsonl").open("rb") as raw,(path/"truth.jsonl").open("rb") as ground:
            for line,r,g in zip(inputs,raw,ground,strict=True):
                tag=json.loads(line)[1]
                if tag in used:continue
                used.add(tag)
                rec=get(line)
                k,fam,i,t,bank,o=rec
                words=wide.decide(bank,t,img)
                orig=json.loads(r)
                need(k==orig[0] and final_trial.report(words)==orig[1]["wide"],"unchanged baseline")
                if controls is None:
                    controls=audit_mutations(rec,json.loads(g),orig)
                rows=json.loads(line)[4]
                # Reverse physical order. Swap the signs of the tick and all slopes.
                need(wide.decide(stream.build(list(reversed(rows))),t,img)==words,"physical permutation")
                rev=[[a,6-j,x,c] for a,j,x,c in rows]
                target=wide.decide(stream.build(rev),-t,img)
                need(target==words if t else target[:6]+target[7:]==words[:6]+words[7:],"orientation")
                perm=[(19*i+3)%64 for i in range(64)]
                def rotate(v):
                    return [(v[p]^((j&1)<<15)) if (v[p]&32767) else 0 for j,p in enumerate(perm)]
                b=stream.build([[a,j,rotate(x),c] for a,j,x,c in rows])
                q=wide.decide(b,t,img)
                need(tuple(rotate(words[0]))==q[0] and words[1:]==q[1:],"signed rotation")
                digest.update(bytes.fromhex(k))
                count+=1
        families[path.name]=len(used)
    return dict(selected_families=families,permutation_tests=3*count,keys_sha256=digest.hexdigest(),alterations=controls)

def contacts(path,img):
    results=[]
    for line in path.open("rb"):
        m=json.loads(line)
        rows=m["rows"]
        t=m["T"]
        b=stream.build(rows)
        y=ref.solve(b,t)
        q=wide.decide(b,t,img)
        desired=[0]*64
        desired[m["axis"]]=1+(32768 if m["sign"]<0 else 0)
        need(q[1]==("YES" if y["feasible"] else "NO") and list(q[0])==y["words"],"state contact grade")
        if m["preferred"]:
            need(q[1]=="YES" and list(q[0])==desired,"preferred witness")
        else:
            need(not ref.solve(b,t,desired)["delivered_pass"],"alternative changed sign")
        results.append([m["case"],m["preferred"],y["feasible"],q[1],y["bits"],sha(line)])
    need(len(results)==8,"contact coverage")
    return results

def run(path,source):
    img=(HERE/"wide.bin").read_bytes()
    need(img==wide.provision(),"ROM")
    result=dict(midpoints=boundary(),algebra=algebra(img),bad_inputs=bad_inputs(img),
        relations=transforms([source/s for s in ("third","second","fresh","archive","post")],img),
        state_contacts=contacts(path,img))
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":
    os.umask(0o077)
    run(Path(sys.argv[1]),Path(sys.argv[2]))
