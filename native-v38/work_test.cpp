#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <vector>
int main() {
    using namespace m2vk::work;
    std::vector<std::uint8_t> a(32768, 0), b = a;
    b.front() = b.back() = 1;
    assert(likelySparseGeometry(a.data(), b.data(), 0, b.size()));
    b.assign(b.size(), 1);
    assert(!likelySparseGeometry(a.data(), b.data(), 0, b.size()));
    assert(!likelySparseGeometry(a.data(), b.data(), 0, 64));
    for (unsigned e = 0; e < 2; ++e)
        for (unsigned masks = 0; masks < 16; ++masks)
            for (unsigned alpha = 0; alpha < 2; ++alpha)
                for (unsigned effects = 0; effects < 2; ++effects)
                    assert(maskedFragmentCanBeOmitted(e, masks, alpha, effects)
                           == bool(e && !masks && alpha && !effects));
    std::puts("V38 sparse selection and strict fragment gates passed");
}
