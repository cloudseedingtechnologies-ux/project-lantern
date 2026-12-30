#pragma once
// AVX2, little-endian x86, C++17. Exact V66 BF16(Q30) x signed Q40 -> Q70.
// Do not compile with floating point reassociation or fast math.
#include <immintrin.h>
#include <cstdint>
#include <limits>
#ifdef __FAST_MATH__
#error "Exact two-part sums require strict floating point evaluation"
#endif
namespace score69 {
using W=std::uint16_t;using S=std::int64_t;using I=__int128;
static_assert(std::numeric_limits<double>::is_iec559 && std::numeric_limits<double>::digits==53);
static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<float>::digits==24);
inline bool key(W word){
    unsigned a=word&0x7fffU;
    if(!a)return true;
    int e=int(a>>7);
    if(e<97||e>131)return false;
    return e>=104 || ((128U+(a&127U)) & ((1U<<(104-e))-1))==0;
}
// Check before lifting any key to floating point. Common range is fully on-grid.
inline bool row_ok(const W* k){
    auto m=_mm256_set1_epi16(0x7fff),z=_mm256_setzero_si256();
    auto high=_mm256_set1_epi16((132<<7)-1),low=_mm256_set1_epi16(104<<7);
    auto bad=z;
    for(int j=0;j<64;j+=16){
        auto a=_mm256_and_si256(m,_mm256_loadu_si256(reinterpret_cast<const __m256i*>(k+j)));
        auto tiny=_mm256_andnot_si256(_mm256_cmpeq_epi16(a,z),_mm256_cmpgt_epi16(low,a));
        bad=_mm256_or_si256(bad,_mm256_or_si256(tiny,_mm256_cmpgt_epi16(a,high)));
    }
    if(!_mm256_testz_si256(bad,bad))for(int j=0;j<64;j++)if(!key(k[j]))return false;
    return true;
}
inline double horizontal(__m256d x){
    auto s=_mm_add_pd(_mm256_castpd256_pd128(x),_mm256_extractf128_pd(x,1));
    return _mm_cvtsd_f64(_mm_add_sd(s,_mm_unpackhi_pd(s,s)));
}
inline void step(__m256d k,__m256d q,__m256d& hi,__m256d& lo){
    const auto prod=_mm256_mul_pd(k,q);
    const auto whole=_mm256_round_pd(prod,_MM_FROUND_TO_NEAREST_INT|_MM_FROUND_NO_EXC);
    hi=_mm256_add_pd(hi,whole);
    lo=_mm256_add_pd(lo,_mm256_sub_pd(prod,whole));
}
// Inputs are disjoint arrays, n rows of 64 raw BF16 words and H rows of 64 signed
// query integers. Output is head-major [H,stride]. Discard ALL output on false.
// Empty hot spans are allowed. Public contract caps n and stride at 576.
template<int H> inline bool score(const W *keys,unsigned n,const S *q,I *out,unsigned stride){
    static_assert(H>=1 && H<=3);
    if(!q||!out||(!keys&&n)||n>576||stride<n||stride>576)return false;
    alignas(32) double fq[H][64];
    for(int h=0;h<H;h++)for(int c=0;c<64;c++){
        const S x=q[64*h+c];
        if(x<=-(S(1)<<45)||x>=(S(1)<<45))return false;
        fq[h][c]=static_cast<double>(x)*0x1p-8;
    }
    for(unsigned r=0;r<n;r++){
        auto k=keys+64*r;
        if(!row_ok(k))return false;
        __m256d hi[H]{},lo[H]{};
        for(int c=0;c<64;c+=8){
            auto x=_mm_loadu_si128(reinterpret_cast<const __m128i*>(k+c));
            const auto z=_mm_setzero_si128();
            auto a=_mm256_cvtps_pd(_mm_castsi128_ps(_mm_unpacklo_epi16(z,x)));
            auto b=_mm256_cvtps_pd(_mm_castsi128_ps(_mm_unpackhi_epi16(z,x)));
            for(int h=0;h<H;++h){
                step(a,_mm256_load_pd(fq[h]+c),hi[h],lo[h]);
                step(b,_mm256_load_pd(fq[h]+c+4),hi[h],lo[h]);
            }
        }
        for(int h=0;h<H;h++){
            S a=static_cast<S>(horizontal(hi[h]));
            S b=static_cast<S>(horizontal(lo[h])*0x1p38);
            out[h*stride+r]=I(a)*(I(1)<<38)+b;
        }
    }
    return true;
}
}
