from pathlib import Path
import hashlib
s=Path('382.hpp').read_text()
if hashlib.sha256(s.encode()).hexdigest()!='f0cbc567059bf8a0f4ce923bef3a4fd70ae5b954d5ad23e684c011746059ad0d':raise ValueError('wrong header')
def rep(a,b,n=1):
 global s
 if s.count(a)!=n:raise ValueError(a)
 s=s.replace(a,b)
rep('std::vector<u128> page_max_eps_k_q60, page_max_eps_v_q60;', 'std::vector<u128> cold_k, cold_v; // one exact allowance per sealed token\n  std::vector<u128> page_max_eps_k_q60, page_max_eps_v_q60;',2)
rep('    page_max_eps_k_q60.clear();','    cold_k.clear(); cold_v.clear();\n    page_max_eps_k_q60.clear();',2)
rep('        page_max_eps_k_q60.push_back(pg_ek);','''        cold_k.insert(cold_k.end(),recent_eps_k_q60.begin(),recent_eps_k_q60.begin()+page_size);
        cold_v.insert(cold_v.end(),recent_eps_v_q60.begin(),recent_eps_v_q60.begin()+page_size);
        page_max_eps_k_q60.push_back(pg_ek);''')
rep('      page_max_eps_k_q60.push_back(pek);','''      cold_k.insert(cold_k.end(),flat_ek.begin()+pos,flat_ek.begin()+pos+page_size);
      cold_v.insert(cold_v.end(),flat_ev.begin()+pos,flat_ev.begin()+pos+page_size);
      page_max_eps_k_q60.push_back(pek);''')
rep('''        flat_ek.push_back(page_max_eps_k_q60[p]);
        flat_ev.push_back(page_max_eps_v_q60[p]);''','''        flat_ek.push_back(cold_k.at(flat_ek.size()));
        flat_ev.push_back(cold_v.at(flat_ev.size()));''')
for x in 'kv':
 a=f'page_max_eps_{x}_q60[pid]'
 rep(f'{a} = std::max({a}, new_e{x}_q60);',f'''cold_{x}.at(rel)=new_e{x}_q60;
      {a}=*std::max_element(cold_{x}.begin()+pid*page_size,cold_{x}.begin()+(pid+1)*page_size);''')
rep('    s.captured_generation = snapshot_generation;','    s.cold_k=cold_k; s.cold_v=cold_v;\n    s.captured_generation = snapshot_generation;')
rep('    sink_tokens_q30 = s.sink_tokens_q30;', '''    auto staged=*this;
    staged.restore_checked(s);
    *this=std::move(staged);
  }
 private:
  void restore_checked(const StreamingCacheSnapshotV61& s) {
    cold_k=s.cold_k; cold_v=s.cold_v;
    sink_tokens_q30 = s.sink_tokens_q30;''')
rep('  void repartition_non_sink_and_rebuild(', ' public:\n  void repartition_non_sink_and_rebuild(')
rep('    return acc;\n  }\n\n  void verify_generation', '''    auto add=[&](u128 x){acc=splitmix64_v61(acc ^ uint64_t(x)); acc=splitmix64_v61(acc ^ uint64_t(x>>64));};
    add(global_anchor_radius_v_tilde_hi_q60); add(global_max_v_tilde_norm_hi_q60);
    add(global_eps_k_hi_q60); add(global_eps_v_hi_q60);
    for(auto x:box_vmin_q30)add(x);
    for(auto x:box_vmax_q30)add(x);
    for(const auto* row:{&cold_k,&cold_v,&sink_eps_k_q60,&sink_eps_v_q60,&recent_eps_k_q60,&recent_eps_v_q60,&page_max_eps_k_q60,&page_max_eps_v_q60}){
      add(row->size());for(auto x:*row)add(x);
    }
    for(auto x:expected_epochs)add(x);
    add(w_recent_target);add(kv_head_id);add(g_gqa);add(uint64_t(sketch_mode));add(d_hi_split_override);
    return acc;
  }

  void verify_generation''')
rep('    require_v61(box_bound_generation == snapshot_generation,','''    require_v61(cold_k.size()==sealed_pages.size()*page_size && cold_v.size()==cold_k.size() &&
      sink_eps_v_q60.size()==sink_tokens_q30.size() && recent_eps_v_q60.size()==recent_tokens_q30.size() &&
      page_max_eps_v_q60.size()==sealed_pages.size(),"additional ledger lengths");
    require_v61(box_bound_generation == snapshot_generation,''')
rep('                "rollback_to_snapshot: restored content digest mismatch");','''                "rollback_to_snapshot: restored content digest mismatch");
    verify_generation_binding_fail_closed();''')
Path('fixed.hpp').write_text(s)
for fn in ['383','probe']:
 src=Path(fn+'.cpp').read_text()
 Path(fn+'_fixed.cpp').write_text('\n'.join('#include "fixed.hpp"' if l.startswith('#include "382') else l for l in src.splitlines())+'\n')
