#pragma once
#include "lantern_v73_host.hpp"
#include <cmath>
#include <cstring>
#include <iostream>

namespace lr=lantern_report;
using Word=std::uint16_t;
inline void ensure(bool condition,const char* message) {
  if (!condition) throw std::runtime_error(message);
}
struct Initial {
  std::uint8_t certified=0,tier=1,poisoned=0;
  int active_pages=1,total_pages=1;
  float z_deliv[64]{};
};
struct Tier2 {
  std::uint8_t certified=0,poisoned=0;
  double z_deliv[64]{};
};
struct Real {
  std::uint32_t T=132,H_q=1,H_kv=1,D=64,layer_idx=7,sink=4,cold_pages=1;
  std::vector<Word> Q_bf16,K_bf16,V_bf16;
};
template<class Scalar> struct Case {
  std::string name;
  int T=132;
  std::vector<Scalar> Q,K,V;
  bool expect_refuse_always=false,expect_refuse=false;
  explicit Case(std::string title) : name(title),Q(64),K(T*64),V(T*64) {}
};
inline Word bf(float v) {
  std::uint32_t w;std::memcpy(&w,&v,4);
  ensure(!(w&65535),"inexact BF16 fixture");
  return Word(w>>16);
}
inline double wide(Word w) {
  std::uint32_t x=std::uint32_t(w)<<16;
  float v;std::memcpy(&v,&x,4);return double(v);
}
inline double widen(const double& v) {return v;}
inline double widen(const Word& w) {return wide(w);}
inline void expand(const std::vector<Word>& src,std::vector<double>& dest) {
  ensure(src.size()==dest.size(),"expansion size");
  for (std::size_t i=0;i<src.size();++i) dest[i]=wide(src[i]);
}
inline void decline(lr::CpuEvents& cpu,bool computed=false) {
  cpu.start_refinement();if (computed) cpu.produced_refinement();
}
inline void approve(lr::CpuEvents& cpu) {
  decline(cpu,true);cpu.accepted_refinement();
}
