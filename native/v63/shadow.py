from pathlib import Path
s=Path('387.hpp').read_text()
k='  return out;\n}\n\n// Upgraded V62 Key Score'
if s.count(k)!=1:raise ValueError()
Path('blank.hpp').write_text(s.replace(k,'''  // Data-flow negative control. Preserve lease. Empty every staged payload.
  std::fill(out->cold_tier_arena_64b.begin()+out->seg_aligned_bytes[0],out->cold_tier_arena_64b.end(),0);
'''+k))
Path('blank.cpp').write_text(Path('388.cpp').read_text().replace(next(Path('.').glob('387_*')).name,'blank.hpp'))
