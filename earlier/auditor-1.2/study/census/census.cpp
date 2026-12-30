// Independent census of the finite synthetic design. Requires C++23 and __int128.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <stdexcept>

using I = std::int64_t;
using Wide = __int128_t;
using Word = std::uint16_t;
constexpr I gain = (I{1} << 24) / 1279;
constexpr std::array families{"row","cancellation","words","edge","completion","constant"};
constexpr std::array routes{"active","dense"};
constexpr std::array first{-32768,32767,0,404}, at{0,1,32,63};
constexpr int width = 1024;

I nearest(I n, I d) {
    I mag = std::abs(n), q = mag / d, r = mag % d;
    q += 2*r > d || (2*r == d && (q & 1));
    return n < 0 ? -q : q;
}
I decode(Word w) { // units of 2^-24
    int e = (w >> 10) & 31;
    I f = w & 1023;
    if (e == 31) throw std::domain_error("nonfinite");
    I mag = e ? (1024+f) << (e-1) : f;
    return (w >> 15) ? -mag : mag;
}
Word pack(I n, I d=1) { // value (n/d) in units of 2^-24
    I mag = std::abs(n);
    int shift = std::max(0, int(std::bit_width(std::uint64_t(mag/d))) - 11);
    I bits = shift*1024 + nearest(mag, d << shift);
    if (bits >= 0x7c00) throw std::overflow_error("binary16");
    return Word(bits | (n < 0 ? 0x8000 : 0));
}
void controls() {
    for (int sign : {0,0x8000}) for (int k=0; k<0x7c00; ++k) {
        Word w = Word(sign+k);
        I a = decode(w);
        if (pack(a) != (k ? w : 0)) throw std::logic_error("finite round trip");
        if (k == 0x7bff) continue;
        I mid = a + decode(Word(w+1));
        int s = sign ? -1 : 1;
        if (pack(mid,2) != w+(k&1) || pack(2*mid-s,4) != w || pack(2*mid+s,4) != w+1)
            throw std::logic_error("adjacent endpoints");
    }
}
// Producer stages expressed in Q30, using a floor quotient and the low bits.
I snap(I x, int drop) {
    I base = x >> drop, unit = I{1} << drop, tail = x & (unit-1);
    return (base + (tail + (base & 1) > unit/2)) * unit;
}
I baseline(int a, int b, int c, bool dense) {
    if (dense) {
        I k = I{256}*(4*a+2*b+c);
        return ((k + (k<0 ? -3 : 3))/7)*256;
    }
    I x = snap(a,2)/4, z = snap(b,2)/4;
    I hot = snap(1024*x*gain,16), cold = snap(255*z*gain,17);
    return snap(hot+cold,18)/64;
}
// Prescribed result via the independent reduced fractions in ORACLE.md.
I model(int a, int b, int c, bool dense) {
    if (dense) return 256*nearest(256*(4*a+2*b+c),7);
    I p = nearest(gain*nearest(a,4),64), q = nearest(255*gain*nearest(b,4),131072);
    return 4096*nearest(p+2*q,4);
}
struct Triple { int a,b,c; };
int wrap(int x) { return std::int16_t(x); }
Triple input(int family, int t, int v, int j) { // fourth input is always masked
    int affine = (2*j+1)*v;
    switch (family) {
    case 0: {
        auto row = [&](int i) { return wrap(i==t ? affine+113*j : 16001*i+977*j-14871); };
        return {row(0),row(1),row(2)};
    }
    case 1: {
        int x = wrap(affine+41*j), a = x >> 2, offset = 203*(x-4*a)-301;
        int residual = std::array{0,1,-1,(j%2 ? -1 : 1)*(j+1)}[t];
        return {a,offset-2*a,residual-2*offset};
    }
    case 2: {
        int x = 193*j-4096+4553*t;
        return {wrap(x),wrap(x+911),wrap(x+1822)};
    }
    case 3: {
        int x = wrap(j%2 ? -v : v);
        return {x,x,x};
    }
    case 4: {
        int x = 127*j-3000;
        return {x,x+37,j==1 ? first[t] : x+74};
    }
    case 5: {
        int x = wrap(affine+7919*t*(j+1));
        return {x,x,x};
    }
    default: throw std::logic_error("family");
    }
}
Word edge(int a, int t) {
    Word w = pack(I{32768}*a*(t%2 ? 11 : 9),5);
    if (t==3) ++w;
    if (t==2 && (w & 32767)) --w;
    return w;
}
struct Counts {
    int finite{}, rejected{}, ok{}, boundary{}, zeros{}, matches{}, inaccurate{}, changed{};
};
void tally(Counts &counts, int family, int t, bool dense, int code) {
    Wide target2=0, error2=0;
    I ymax=INT64_MIN, hmax=INT64_MIN;
    int yi=-1, hi=-1, v=code-32768;
    bool match=true;
    for (int j=0; j<64; ++j) {
        auto [a,b,c] = input(family,t,v,j);
        I produced = baseline(a,b,c,dense);
        if (produced != model(a,b,c,dense)) throw std::logic_error("unshifted model");
        Word w = pack(produced);
        if (family==2 && j==at[t]) w=Word(code);
        if (family==3) w=edge(a,t);
        if ((w & 0x7c00)==0x7c00) { ++counts.rejected; return; }
        if (family==4 && j==1) c=v;
        match &= w == pack(model(a,b,c,dense));
        // Common denominator 7*2^24. Widen operands before squaring.
        I y = I{65536}*(4*a+2*b+c), h = 7*decode(w);
        target2 += Wide(y)*y;
        error2 += Wide(y-h)*(y-h);
        if (y>ymax) { ymax=y; yi=j; }
        if (h>hmax) { hmax=h; hi=j; }
    }
    bool ok = 100*error2 <= target2;
    ++counts.finite;
    counts.ok += ok;
    counts.boundary += 100*error2 == target2;
    counts.zeros += target2 == 0;
    counts.matches += match;
    counts.inaccurate += match && !ok;
    counts.changed += ok && yi!=hi;
}
int main() {
    controls();
    std::cout << "family,variant,route,start,finite,rejected_nonfinite,exact_PASS,exact_FAIL,"
                 "on_boundary,zero_target,bit_model_PASS,bit_model_FAIL,fp_match_inaccurate,accurate_label_changed\n";
    for (int f=0; f<6; ++f) for (int t=0; t<4; ++t) for (int r=0; r<2; ++r)
        for (int lo=0; lo<65536; lo+=width) {
            Counts c;
            for (int k=lo; k<lo+width; ++k) tally(c,f,t,r!=0,k);
            std::cout << families[f] << ',' << t << ',' << routes[r] << ',' << lo << ','
                      << c.finite << ',' << c.rejected << ',' << c.ok << ',' << c.finite-c.ok
                      << ',' << c.boundary << ',' << c.zeros << ',' << c.matches << ','
                      << c.finite-c.matches << ',' << c.inaccurate << ',' << c.changed << '\n';
        }
    return !std::cout.flush();
}
