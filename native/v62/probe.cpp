#include "382.hpp"
#include <iostream>
#include <chrono>
using namespace qforge_w136_v61;
using Cache=GqaStreamingKvHeadCacheV61;
auto token(int i){
 std::vector<SignedQ30Iv> k(64,rational_to_q30_iv(1,2)),v(64,rational_to_q30_iv(i%11-5,8));
 return RetainedTokenQ30{k,v,vec_l2_norm_hi_q30(v.data(),64)};
}
Cache fresh(int n,int peak){
 Cache a;
 for(int i=0;i<n;i++)a.append_streaming_token(token(i),i==peak?100:1,i==peak?80:2);
 return a;
}
int main(int argc,char**){
 Cache a=fresh(64,4);auto s=a.capture_snapshot();
 auto print=[](const Cache& x){std::cout<<(long)x.global_eps_k_hi_q60<<" "<<(long)x.global_eps_v_hi_q60<<"\n";};
 a.overwrite_token_at_index(4,token(4),1,2);
 std::cout<<"overwrite ";print(a);std::cout<<"fresh ";print(fresh(64,-1));
 a.rollback_to_snapshot(s);a.evict_oldest_non_sink_token();
 std::cout<<"evict ";print(a);
 a.rollback_to_snapshot(s);
 auto bad=s;bad.global_anchor_radius_v_tilde_hi_q60=1;
 try{a.rollback_to_snapshot(bad);a.verify_generation_binding_fail_closed();std::cout<<"inconsistent radius accepted "<<(long)a.global_anchor_radius_v_tilde_hi_q60<<"\n";}catch(const V61CertError&){std::cout<<"inconsistent radius rejected\n";}
 a.rollback_to_snapshot(s);a.append_streaming_token(token(64));
 bad=s;bad.recent_tokens_q30[0]=token(39);
 try{a.rollback_to_snapshot(bad);}catch(const V61CertError&){std::cout<<"after rejected rollback length "<<a.current_seq_len()<<" previous 65\n";}
 if(argc==1)return 0;
 Cache g;using clock=std::chrono::steady_clock;
 for(int n:{64,256,1024,2048}){
  while(g.current_seq_len()<unsigned(n))g.append_streaming_token(token(g.current_seq_len()));
  auto t=clock::now();
  for(int i=0;i<100;i++)g.verify_generation_binding_fail_closed();
  auto us=std::chrono::duration<double,std::micro>(clock::now()-t).count()/100;
  auto tok=token(9);t=clock::now();
  for(int i=0;i<10;i++)g.append_streaming_token(tok);
  std::cout<<n<<" verify_us "<<us<<" nonseal_append_us "<<std::chrono::duration<double,std::micro>(clock::now()-t).count()/10<<"\n";
 }
}
