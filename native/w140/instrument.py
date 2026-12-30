"""Generate a second, observable copy of only the route, leaving #392 untouched."""
import hashlib,sys
from pathlib import Path
out=Path(sys.argv[1]); out.mkdir(exist_ok=True,parents=True)
src=next(Path('vendor').glob('392_*.hpp'))
if hashlib.sha256(src.read_bytes()).hexdigest()!='1d5ca9d31887708c60c9d6099aed695f16b16f28b9f5460f3110fbd6e3177251':
    raise RuntimeError('Unexpected #392')
s=src.read_text()
start=s.index('inline ProgressiveRouteResultV65 route_progressive_packets_outward_v65(')
r=s[start:s.index('\n}',start)+2]
# Extract verbatim native arithmetic for both the gate and the running dot product.
gate=r[r.index('    bool all_certified'):r.index('    if (all_certified) break;')]
dot=r[r.index('      for (int h = 0; h < H; ++h) {',r.index('      decode_progressive_value_page_v65(')):r.index('\n    }\n\n    // Outward-rounded Q4.60')]
r=r.replace('route_progressive_packets_outward_v65(', 'experiment(Probe& trace,')
r=r.replace('  if (plan_progressive_bounded_2page_exchange_v65(', '  if (trace.choose(',2)
if r.count('trace.choose(')!=2:raise RuntimeError('planner hooks')
r=r.replace("  res.first_bits.resize", """  if(trace.scout)for(int p=0;p<cold_pages;++p){
    // Stop one positive-price layer below the proposed plan.
    if(st[p]==5 && exact12_flags[p])--st[p];
    if(trace.blocks && st[p]==3)--st[p];
    if(st[p]>0)--st[p];
  }
  res.first_bits.resize""")
r=r.replace('0.80 * tau_rel','((trace.scout && steps==0)?1.0:0.80) * tau_rel')
r=r.replace('steps >= 1U','steps >= (trace.scout?2U:1U)')
offline=Path('oracle.inc').read_text().replace('/* GATE */',gate).replace('/* DOT */',dot)
r=r.replace('    if (all_certified) break;',offline+'\n    if (all_certified) break;')
(out/'instrumented.hpp').write_text('#include "'+src.name+'"\n#include "probe.hpp"\nnamespace qforge_w139_v65 {\n'+r+'\n}\n')
