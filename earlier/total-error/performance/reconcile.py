"""Static audit of display values from Cobalt's report. No benchmarks or hardware access.
Run with no args to recalculate the display arithmetic. Optional two args:
  path to pasted Cobalt transcript and extracted v1 Lantern-Audit root.
These let the receiver verify the exact cited source versions as well.
"""
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json
import sys

PINS = {
    'transcript': 'bb64351bf255c43b79136cb5f44b9c16a87e6aef7ce8d01797a3d3d34e72fb33',
    'auditor/lantern.py': 'fb3e840fd357e15143a11eec90a6885dbf31944caeb1a24e945779b8faa71597',
    'originals/Lantern_V71_Frozen_2026-12-26.zip': 'b39cd25df54d70cda138747613eca3f9f8c6d9aa2fd1204a28ef14dc4e460c1e',
    'originals/V71_CODEX_HANDOFF_NOTE.md': '360cd5eb4c9ad286ab05ede28d4986a4515b1b40b537cd86e6fa3df26eb2b1e9'
}
def verify(transcript, root):
    for p, pin in PINS.items():
        src = transcript if p=='transcript' else root/p
        if sha256(src.read_bytes()).hexdigest()!=pin:
            raise ValueError('input mismatch '+p)
    with ZipFile(root/'originals/Lantern_V71_Frozen_2026-12-26.zip') as z:
        source=z.read('v71_suite/benchmark_v71.py').decode().splitlines()
        receipt=json.loads(z.read('v71_suite/results/v71_benchmark_receipt.json'))
        if 'dir="/tmp"' not in source[59] or receipt['host'] not in source[338]:
            raise ValueError('unexpected host source')
        rows=receipt['track3_concurrent_pipelined_odirect']
        hits=[r for r in rows if r['n_threads']==8 and r['P']==256 and
              r['mode']=='HOT_K_COLD_V' and r['regime']=='LC_Realistic']
        if len(hits)!=1 or [hits[0][k] for k in ('dense_qps','lantern_qps')]!=[2706.2,2490.5]:
            raise ValueError('unexpected receipt')
    print('Static sources match supplied versions.',file=sys.stderr)

def disp(x):
    # Use exact fractions throughout. Round only to print.
    return f'{float(x):.6f}'

def calculate():
    # Transcribed QPS pairs. These have different deadlines and residency policies.
    ratios={
        'shadow_16k_cold_5ms':('4190.6','1113.3'),
        'coldall_16k_cold_5ms':('2408.8','1113.3'),
        'shadow_32k_cold_10ms':('1745.3','541.0'),
        'coldall_32k_cold_10ms':('907.7','541.0'),
        'v71d_16k_hot_2ms_progress':('4553','1480'),
        'v71d_16k_hot_2ms_final':('4838','2015'),
        'v71d_32k_hot_5ms':('2511','1208'),
        'v72_32k_hot_5ms':('1966','1208'),
    }
    rates={k:dict(qps=list(v),ratio=disp(F(v[0])/F(v[1]))) for k,v in ratios.items()}
    checks={}
    for name,offer,achieved in [('Dense',550,'541.0'),('ColdAll',900,'907.7'),('Shadow',1750,'1745.3')]:
        ratio=F(achieved)/offer
        checks[name]=dict(offer_qps=offer,shown_qps=achieved,percent_of_offer=disp(100*ratio),
                          v1_drain_screen_if_same_run='below floor' if ratio<F(99,100) else
                             'above offer' if ratio>1 else 'inside range only',
                          exact_10000_duration_ns_is_integer=(10000*10**9)%offer==0,
                          jobs_per_20s=20*offer)
    gap=F('5.54')-5
    # A subtraction for sensitivity only. Quantiles of paired data need the original traces.
    return dict(scope='display arithmetic only',source_pins=PINS,rates=rates,
                conditional_32k_10ms=checks,
                ms_at_32k_250qps=dict(shadow='5.54',dense='4.75',excess_over_5=disp(gap),
                                     hypothetical_headroom_if_shifted_down_593us=disp(F('.593')-gap)),
                flat_more_blocks=2607-2051,flat_extra_percent=disp(100*F(2607-2051,2051)),
                dense_828_requested_decimal_GBs_if_2051_blocks=disp(F(828*2051*4096,10**9)),
                isolated_4bit_ratio=disp(F(870,645)),isolated_8bit_ratio=disp(F(1077,1414)),
                serial_cpu_ratio_if_all_unpack_4bit=disp(1/(1-F('0.044')+F('0.044')*F(645,870))),
                bytes_per_context_shadow=1480*1024,KiB_four_shadows=1480*4,
                four_exact_key_MiB_if_BF16_at_32804=disp(F(32804*64*2*4,2**20)),
                tiny_reported_max_error_percent=disp(100*F('0.01006')))

if __name__=='__main__':
    if len(sys.argv)==3:verify(*map(Path,sys.argv[1:]))
    elif len(sys.argv)!=1:raise SystemExit('supply either no arguments or the transcript and audit root')
    print(json.dumps(calculate(),indent=2,sort_keys=True))
