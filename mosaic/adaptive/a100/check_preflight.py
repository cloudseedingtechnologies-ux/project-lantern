"""Offline tests only. No Drive, CUDA, native code, Colab or network."""
import pathlib,hashlib,json,ast,math,types,statistics,re,shlex,struct,copy,tempfile
K=pathlib.Path(__file__).resolve().parent
def need(ok,why):
    if not ok:raise ValueError(why)
require_ok=need

def parse_ptxas_kernels(ptx_txt: str):
        kernels = []
        cur = None
        for ln in ptx_txt.splitlines():
            m_fn = re.search(r"Compiling entry function '([^']+)'", ln)
            if m_fn:
                if cur is not None:
                    kernels.append(cur)
                cur = {"mangled": m_fn.group(1), "stack": None, "spill_st": None, "spill_ld": None, "regs": None}
                continue
            if cur is not None:
                m_sp = re.search(r"(\d+)\s+bytes stack frame,\s*(\d+)\s+bytes spill stores,\s*(\d+)\s+bytes spill loads", ln)
                if m_sp:
                    cur["stack"] = int(m_sp.group(1))
                    cur["spill_st"] = int(m_sp.group(2))
                    cur["spill_ld"] = int(m_sp.group(3))
                m_rg = re.search(r"Used\s+(\d+)\s+registers", ln)
                if m_rg:
                    cur["regs"] = int(m_rg.group(1))
        if cur is not None:
            kernels.append(cur)
        zero_sp = sum(1 for k in kernels if k["stack"] == 0 and k["spill_st"] == 0 and k["spill_ld"] == 0)
        spillers = [k for k in kernels if not (k["stack"] == 0 and k["spill_st"] == 0 and k["spill_ld"] == 0)]
        return kernels, zero_sp, len(kernels), spillers

def instrument(source):
        line=r'<< ",\"nominal_f64_hex\":" << vec64_hex_json(ho14[h].z_nom_f64)'
        extra='<< ",\\"reference_f64_hex\\":" << vec64_hex_json(yr)\n             << ",\\"v13_delivered_f64_hex\\":" << vec64_hex_json(ho13[h].z_deliv_f64)\n             '
        require_ok(source.count(line)==1,"ambiguous instrumentation site")
        return source.replace(line,extra+line)

def check_g1(d):
        require_ok(d["total_false_accepts"]==0 and d["bf16_attack_calls"]==78,"G1 totals")
        for v in ("v10","v11","v12","v13","v14"):
            require_ok(d["bf16_sound_pass_"+v]==78 and d["bf16_false_accepts_"+v]==0 and
                       re.fullmatch("[0-9a-f]{1,16}",d["cross_gpu_digest_"+v+"_hex"]),"G1 "+v)
        require_ok(d["v14_atk26_bf16_tiers"]==[0,1,15,2],"tier control")
        for k in ("v13_atk23_massive_sink_25k_s0_certified","v14_atk23_massive_sink_25k_s0_certified",
                  "v13_atk24_super4_centroid_needle_certified","v14_atk25_tail_fold_aligned_sum_trap_certified",
                  "v14_atk26_gqa_shared_t15_mixed_group_certified"):
            require_ok(d[k]=="3/3",k)
        require_ok(d["v13_mask_popcount_mismatches"]==d["v14_mask_popcount_mismatches"]==0,"G1 mask")

def ints(v,bf):
        require_ok(len(v)==128,"expected 128 words")
        out=[]
        for word in v:
            require_ok(re.fullmatch(r"[0-9a-f]{16}",word),"word format")
            b=int(word,16)
            e=(b>>52)&2047
            require_ok(e!=2047,"nonfinite word")
            n=(b&((1<<52)-1))|((e>0)<<52)
            if n:
                n<<=max(e-1,0)
                if bf:
                    # BF16 minimum 2^-133 and 8 significant bits, upper exponent 127.
                    require_ok(n.bit_length()<=1202 and not n% (1<<max(941,n.bit_length()-8)),"not BF16")
            out.append(-n if b>>63 else n)
        return out

def exact_gate(ref,v):
        require_ok(100*sum((a-b)**2 for a,b in zip(ref,v))<=sum(a*a for a in ref),"10% vs FP64 reference")

def verify_case(data,ph_path,args_str,tag):
        args=shlex.split(args_str)
        batch=int(args[args.index("--batch-seqs")+1])
        independent="--indep-files" in args
        src=[pathlib.Path(p).name for p in args if p.endswith(".rkv")]
        require_ok(len(src)==len(set(src))==(batch if independent else 1),"input count")
        require_ok(data["batch_mode"]==("independent_sequences" if independent else "replicated") and
                   data["B_seq"]==batch and data["unique_files"]==len(src) and data["input_files"]==src and
                   data["T"]==131076 and data["H_q_total"]==28*batch and data["H_kv_total"]==4*batch and
                   data["P_cold"]==1023 and data["deliv_fmt"]==2 and data["iters"]==15,"paired geometry")
        for v in ("v13","v14"):
            record=data["certification"][v]
            require_ok(record["refused"]==record["sound_violations"]==record["mask_popcount_mismatches"]==0,tag+" coverage")
            require_ok(sum(record[k] for k in ("s0","s1","t15","t2"))==28*batch,tag+" tiers")
            require_ok(data["v7"+v[1:]+"_config"]["supertree_mode"]=="off","common-off control")
        for name in ("dp4a-s0","tail-fold","scalar-parsel","gqa-t15","fp64-hot","sparse-t15"):
            require_ok(data["v714_config"][name.replace("-","_")]==int(args[args.index("--"+name)+1]),"misapplied "+name)
        pt=data["paired_timing"]
        require_ok(pt["order_policy"]=="alternating_cyclic_it_mod_3","rotation")
        for arm in ("dense_gqa","v72_13_control","v72_14_hbm_breaker"):
            times=pt[arm]["event_ms"]
            require_ok(len(times)==15 and all(math.isfinite(t) and t>0 for t in times),"timings")
            require_ok(math.isclose(pt[arm]["p50_ms"],statistics.median(times),rel_tol=2e-5,abs_tol=1e-6),"median")
        rows=ph_path.read_text().splitlines()
        require_ok(len(rows)==28*batch,"perhead coverage")
        for h,line in enumerate(rows):
            r=json.loads(line)
            file=src[h//28 if independent else 0]
            require_ok(r["file"]==file and r["layer"]==int(file[-6:-4]) and
                       (r["seq_idx"],r["head"],r["global_head"],r["kv_group"])==(h//28,h%28,h,h//7)
                       and r["fmt"]=="BF16" and r["T"]==131076 and r["delivered"] and r["gpu_certified"],"IDs")
            for key,ct in (("stage1","stage1_active_pages"),("final","gpu_active_pages")):
                m=bytes.fromhex(r[key+"_active_page_mask_hex"])
                require_ok(len(m)==128 and m[-1]<128 and int.from_bytes(m,"little").bit_count()==r[ct],"page mask")
            ref=ints(r["reference_f64_hex"],False)
            for field in ("delivered_f64_hex","v13_delivered_f64_hex"):
                exact_gate(ref,ints(r[field],True))
        MISSION8_STATE.setdefault("verified_cases",[]).append(tag)

def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise ValueError("unexpected pass")
for a in (0,1,-1,1<<990):
    exact_gate([10*a],[11*a])
    if a:reject(exact_gate,[10*a],[12*a])
reject(exact_gate,[0],[1])
def word(x):return struct.pack(">d",x).hex()
for x in (0.,-0.,2.**-133,1.,-1.,255.*2.**120):
    ints([word(x)]*128,True)
for x in (math.inf,math.nan,2.**128,2.**-134,1+2.**-8):
    reject(ints,[word(x)]*128,True)
MISSION8_STATE={}
def check(b,indep):
    flags=['dp4a-s0','tail-fold','scalar-parsel','gqa-t15','fp64-hot','sparse-t15']
    names=['s%d_L07.rkv'%i for i in range(b if indep else 1)]
    args=f'--batch-seqs {b} '+(' --indep-files ' if indep else ' --file ')+' '.join(names)+' '+' '.join('--'+x+' 1' for x in flags)
    c=dict(refused=0,sound_violations=0,mask_popcount_mismatches=0,s0=28*b,s1=0,t15=0,t2=0)
    t=dict(order_policy='alternating_cyclic_it_mod_3')
    for a in ('dense_gqa','v72_13_control','v72_14_hbm_breaker'):t[a]=dict(event_ms=[1.]*15,p50_ms=1.)
    d=dict(batch_mode='independent_sequences' if indep else 'replicated',B_seq=b,unique_files=len(names),input_files=names,T=131076,H_q_total=28*b,H_kv_total=4*b,P_cold=1023,deliv_fmt=2,iters=15,certification=dict(v13=c,v14=c),v713_config=dict(supertree_mode='off'),v714_config=dict(supertree_mode='off',**{f.replace('-','_'):1 for f in flags}),paired_timing=t)
    rows=[]
    for h in range(28*b):
        rows.append(dict(file=names[h//28 if indep else 0],layer=7,seq_idx=h//28,head=h%28,global_head=h,kv_group=h//7,fmt='BF16',T=131076,delivered=True,gpu_certified=True,stage1_active_page_mask_hex="00"*128,final_active_page_mask_hex="00"*128,stage1_active_pages=0,gpu_active_pages=0,reference_f64_hex=[word(10.)]*128,delivered_f64_hex=[word(11.)]*128,v13_delivered_f64_hex=[word(9.)]*128))
    ph=types.SimpleNamespace(read_text=lambda:'\n'.join(map(json.dumps,rows)))
    verify_case(d,ph,args,'ok')
    c['refused']=1
    reject(verify_case,d,ph,args,'bad')
    c['refused']=0
    rows[0]['delivered_f64_hex'][-1]=word(12.)
    reject(verify_case,d,ph,args,'bad')
    rows[0]['delivered_f64_hex'][-1]=word(11.)
    rows[0]['file']='wrong'
    reject(verify_case,d,ph,args,'bad')
for b,indep in ((1,False),(8,False),(8,True)):check(b,indep)
print("PASS • exact host-boundary and BF16 checks, 3 mock modes, 9 invalid paired records")
