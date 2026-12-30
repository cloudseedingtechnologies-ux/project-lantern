from pathlib import Path
hdr=next(Path('.').glob('377*'));src=next(Path('.').glob('378*')).read_text()
stub='uint32_t final_skipped = res.unread_phys_pages_skipped;'
if src.count(stub)!=1:raise ValueError()
src=src.replace(stub,stub+r'''
        std::cerr << "OPEN";for(auto id : res.opened_phys_page_ids) std::cerr<<" "<<id;std::cerr<<"\n";''')
Path('log.cpp').write_text(src)
t=hdr.read_text()
i=t.index('  void refresh_global_value_anchor_radius_q60()')
j=t.index('  bool append_streaming_token(',i)
a=t[i:j];b=a[a.index('    u128 rad_sq'):]
t=t[:i]+'''  std::vector<int64_t> vmin,vmax;
  uint32_t valid_n=0;
  void extend(const RetainedTokenQ30& t){
    if(!valid_n){vmin.resize(d_v);vmax.resize(d_v);}
    for(uint32_t j=0;j<d_v;j++){
     auto z=t.v_q30[j];
     if(!valid_n||z.lo<vmin[j])vmin[j]=z.lo;
     if(!valid_n||z.hi>vmax[j])vmax[j]=z.hi;
    }
    ++valid_n;
  }
  void recalc(uint64_t max_vn_q30){
'''+b+'''  void refresh_global_value_anchor_radius_q60(){
   valid_n=0;uint64_t mv=0;
   auto scan=[&](const RetainedTokenQ30& t){extend(t);mv=std::max(mv,t.v_norm_hi_q30);};
   for(auto& x:sink_tokens_q30)scan(x);
   for(auto& pg:sealed_pages)for(auto& x:pg.cold_tokens_q30)scan(x);
   for(auto& x:recent_tokens_q30)scan(x);
   global_max_v_tilde_norm_hi_q60=static_cast<u128>(mv)<<30;
   if(valid_n)recalc(mv);else global_anchor_radius_v_tilde_hi_q60=0;
  }
''' +t[j:]
t=t.replace('    RetainedTokenQ30 tok_c = tok;', '''    if(valid_n!=current_seq_len()){
      refresh_global_value_anchor_radius_q60();
      global_max_v_tilde_norm_hi_q60=std::max(vn60,global_max_v_tilde_norm_hi_q60);
    }
    extend(tok);recalc(static_cast<uint64_t>(global_max_v_tilde_norm_hi_q60>>30));
    RetainedTokenQ30 tok_c = tok;''')
Path('fixed.hpp').write_text(t)
Path('fix.cpp').write_text(src.replace(hdr.name,'fixed.hpp').replace('if (qmode != KvQuantModeV59::FP32_EXACT) {\n      cache.refresh_global_value_anchor_radius_q60();','{\n      cache.refresh_global_value_anchor_radius_q60();').replace('            cache.refresh_global_value_anchor_radius_q60();','            // already maintained'))
