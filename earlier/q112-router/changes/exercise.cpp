// Test the exact arithmetic used by wide.diff without pulling in any upstream code.
#include <cstdint>
#include <iostream>
using U128 = unsigned __int128;
#include "wide.inc"
int main() {
    uint64_t dh, dm, dl, nh, nl, ah, al;
    while (std::cin >> dh >> dm >> dl >> nh >> nl >> ah >> al) {
        Q112Sum d{(U128(dm)<<64)|dl,dh};
        U128 n=(U128(nh)<<64)|nl;
        U128 q=0;
        bool exact=false;
        bool valid=q112_div_checked(n,d,q,exact);
        bool add=d.add_exp((U128(ah)<<64)|al);
        std::cout << valid << ' ' << uint64_t(q>>64) << ' ' << uint64_t(q)
                  << ' ' << exact << ' ' << add << ' ' << d.hi << ' '
                  << uint64_t(d.lo>>64) << ' ' << uint64_t(d.lo) << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
