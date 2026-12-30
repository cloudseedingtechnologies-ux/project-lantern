"""Compute the separate Mission 7 measurement panel from Cobalt's private archive.
Run with python3 -IBS receipt.py /path/to/the/original.zip. No GPU required.
"""
from hashlib import sha256
from statistics import median, mean
from pathlib import Path
from zipfile import ZipFile
from collections import defaultdict
from fractions import Fraction
import json,sys

def check(b):
    if not b: raise ValueError("Receipt differs from the pinned record")
f=Path(sys.argv[1])
digest=sha256(f.read_bytes()).hexdigest()
check(digest=="d30ffaf1d4e557d32a05903433f072a631153c5965c69843d8ecd279e58fb37e")
z=ZipFile(f)
manifest=dict()
for line in z.read("SHA256SUMS").decode().splitlines():
    code,name=line.split("  ")
    check(name not in manifest and sha256(z.read(name)).hexdigest()==code)
    manifest[name]=code
check(len(manifest)==54 and len(z.namelist())==55 and set(z.namelist())==set(manifest)|{"SHA256SUMS"})
keys=("v72_12_1_control","v72_13_slayer","dense_gqa")
panel={}
files=set()
for layer in ("00","07","14","21","27"):
    data=json.loads(z.read("paired_b8_indep_L"+layer+".json"))
    check((data["B_seq"],data["unique_files"],data["T"],data["H_q_total"],data["iters"])==(8,8,131076,224,15))
    files.update(data["input_files"])
    c=data["certification"]
    for run in c.values():
        check(sum(run[k] for k in ("s0","s1","t15","t2"))==224 and run["sound_violations"]==run["refused"]==0)
    t=data["paired_timing"]
    check(all(len(t[k]["event_ms"])==15 for k in keys))
    traffic=data["traffic_bytes"]
    panel[layer]=dict(medians_ms=[median(t[k]["event_ms"]) for k in keys],
            tier2=[c[k]["t2"] for k in ("v12","v13")],reported_max_relative=c["v13"]["max_true_rel_err"],
            final_KV_skip=1-traffic["v13_active_kv_pages_final"]/traffic["total_cold_kv_pages"])
check(len(files)==40)
rows=[]
for name in sorted(manifest):
    if not name.startswith("perhead_"): continue
    chunk=[json.loads(s,parse_float=Fraction) for s in z.read(name).splitlines()]
    masks=defaultdict(int)
    for r in chunk:
        check(r["delivered"] and r["gpu_certified"] and len(r["delivered_f64_hex"])==128 and r["fmt"]=="BF16")
        check(0<=r["true_rel_err"]<=Fraction(1,10))
        mask=int(r["final_active_page_mask_hex"],16)
        masks[r["seq_idx"],r["kv_group"]]|=mask
    if "b8_indep" in name:
        data=json.loads(z.read(name.replace("perhead_","paired_")[:-1]))
        check(sum(m.bit_count() for m in masks.values())==data["traffic_bytes"]["v13_active_kv_pages_final"])
    rows+=chunk
print(json.dumps(dict(sha256=digest,verified_members=len(manifest),files=len(files),order=keys,by_layer=panel,
    mean_of_layer_medians_ms=[mean(p["medians_ms"][i] for p in panel.values()) for i in range(3)],
    tier2=[sum(p["tier2"][i] for p in panel.values()) for i in range(2)],
    b8_head_instances=5*224, b8_reported_max_relative=max(p["reported_max_relative"] for p in panel.values()),
    dumped_rows=len(rows),distinct_file_layer_head_keys=len({(r['file'],r['layer'],r['head']) for r in rows}),
    max_dumped_reported_relative=float(max(r["true_rel_err"] for r in rows)),
    scope="Receipt arithmetic only. No dense recomputation or trial of the proposed certificate."),indent=2))
