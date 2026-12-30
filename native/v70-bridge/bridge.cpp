// Test only. Redirect unqualified pread calls inside this translation unit to
// a counting callback. All reader/planner sources in source/ are unedited.
#include "lantern_v68.hpp"
using Read = ssize_t(*)(int, void*, size_t, off_t);
static thread_local Read bridge_read = nullptr;
extern "C" void set_read_hook(Read fn) {bridge_read = fn;}
namespace lantern68 {
static inline ssize_t pread(int fd, void* dst, size_t n, off_t off) {
    return bridge_read ? bridge_read(fd,dst,n,off) : -1;
}
}
#include "lantern_v68.cpp"
// A regression example for the width at the interior cut, not a certificate failure.
extern "C" void witness(uint64_t *a) {
    uint64_t w[128] = {};
    w[0]=uint64_t(1)<<38;
    w[1]=uint64_t(3)<<34;
    auto val=lantern68::split_v68(w,5,4,0);
    a[0]=uint64_t(val.A); a[1]=uint64_t(val.B);
}
