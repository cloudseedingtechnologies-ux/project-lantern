#include "fixed.hpp"
#include <iostream>
#include <random>
using namespace qforge_w136_v61;
using C=GqaStreamingKvHeadCacheV61;
struct Event{int v; unsigned k,e;};
auto tok(Event a){
 std::vector<SignedQ30Iv> k(64,rational_to_q30_iv(1,2)),v(64,rational_to_q30_iv(a.v,8));
 return RetainedTokenQ30{k,v,vec_l2_norm_hi_q30(v.data(),64)};
}
int main(){
 std::mt19937 g(135);C live;
 std::vector<Event> hist;
 unsigned ct[4]={};
 for(int i=0;i<400;i++){
  Event a{int(g()%63)-31,unsigned(g()%200),unsigned(g()%200)};
  int op=hist.size()<70?0:g()%4;
  ++ct[op];
  if(!op){hist.push_back(a);live.append_streaming_token(tok(a),a.k,a.e);}
  if(op==1){hist.erase(hist.begin()+4);live.evict_oldest_non_sink_token();}
  if(op==2){int idx=g()%hist.size();hist[idx]=a;live.overwrite_token_at_index(idx,tok(a),a.k,a.e);}
  if(op==3){auto s=live.capture_snapshot();live.append_streaming_token(tok(a),a.k,a.e);live.rollback_to_snapshot(s);}
  live.verify_generation_binding_fail_closed();
  C ref;
  for(auto x:hist)ref.append_streaming_token(tok(x),x.k,x.e);
  if(live.global_eps_k_hi_q60!=ref.global_eps_k_hi_q60||live.global_eps_v_hi_q60!=ref.global_eps_v_hi_q60||
   live.cold_k!=ref.cold_k||live.cold_v!=ref.cold_v||live.page_max_eps_k_q60!=ref.page_max_eps_k_q60||live.page_max_eps_v_q60!=ref.page_max_eps_v_q60||
   live.box_vmin_q30!=ref.box_vmin_q30||live.box_vmax_q30!=ref.box_vmax_q30||live.global_anchor_radius_v_tilde_hi_q60!=ref.global_anchor_radius_v_tilde_hi_q60)return 2;
 }
 std::cout<<"append, eviction, overwrite, rollback: ";for(auto x:ct)std::cout<<x<<" ";std::cout<<"PASS\n";
}
