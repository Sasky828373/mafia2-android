#include "v35_inflate.hpp"
#include <zlib.h>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>

// Construct the fixed DEFLATE tables independently of the guest.
using m2inflate35::Code;
static unsigned reverse(unsigned x, unsigned bits) {
    unsigned out = 0;
    while (bits--) { out = (out << 1) | (x & 1); x >>= 1; }
    return out;
}
static std::array<Code,512> literalTable() {
    std::array<Code,512> table{};
    constexpr unsigned bases[] = {3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258};
    constexpr unsigned extra[] = {0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0};
    for (unsigned s=0; s<288; ++s) {
        unsigned n=0,c=0;
        if (s<144) { n=8; c=48+s; }
        else if (s<256) { n=9; c=400+s-144; }
        else if (s<280) { n=7; c=s-256; }
        else { n=8; c=192+s-280; }
        Code item{0,static_cast<std::uint8_t>(n),static_cast<std::uint16_t>(s)};
        if (s==256) item.op=96;
        if (s>=257 && s<=285) { item.op=static_cast<std::uint8_t>(16|extra[s-257]); item.val=static_cast<std::uint16_t>(bases[s-257]); }
        if (s>=286) item.op=64;
        for (unsigned i=reverse(c,n); i<512; i+=1u<<n) table[i]=item;
    }
    return table;
}
static std::array<Code,32> distanceTable() {
    std::array<Code,32> table{};
    constexpr unsigned bases[] = {1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577};
    for(unsigned s=0;s<32;++s) {
        table[reverse(s,5)] = s<30 ? Code{static_cast<std::uint8_t>(16|(s<4?0:(s>>1)-1)),5,static_cast<std::uint16_t>(bases[s])} : Code{64,5,0};
    }
    return table;
}
int main() {
    const auto literals=literalTable();
    const auto distances=distanceTable();
    std::mt19937 rng(3907);
    for(unsigned trial=0; trial<256; ++trial) {
        std::vector<std::uint8_t> original(1024+trial*17);
        const unsigned period=1+trial%173;
        for(unsigned j=0;j<period;++j) original[j]=static_cast<std::uint8_t>(rng());
        for(std::size_t j=period;j<original.size();++j) original[j]=original[j-period];
        z_stream z{};
        assert(deflateInit2(&z,6,Z_DEFLATED,-15,8,Z_FIXED)==Z_OK);
        std::vector<std::uint8_t> compressed(compressBound(original.size())+16);
        z.next_in=original.data(); z.avail_in=static_cast<uInt>(original.size());
        z.next_out=compressed.data(); z.avail_out=static_cast<uInt>(compressed.size());
        assert(deflate(&z,Z_FINISH)==Z_STREAM_END);
        const auto n=z.total_out;
        assert(deflateEnd(&z)==Z_OK);
        assert((compressed[0]&7)==3);
        compressed.resize(n+8,0);
        std::vector<std::uint8_t> output(original.size()+258+2,0xa5);
        auto r=m2inflate35::run({compressed.data()+1,compressed.size()-1,static_cast<std::uint32_t>(compressed[0]>>3),5},
            output.data()+1,original.size()+258,0,
            reinterpret_cast<const std::uint8_t*>(literals.data()),9,
            reinterpret_cast<const std::uint8_t*>(distances.data()),5,32768);
        assert(r.stop==m2inflate35::Stop::end && r.produced==original.size());
        assert(std::equal(original.begin(),original.end(),output.begin()+1));
        assert(output.front()==0xa5 && output.back()==0xa5);
        for(std::size_t j=original.size()+1;j<output.size();++j) assert(output[j]==0xa5);
        // Constrained output must preserve the decoded prefix and guard bytes.
        const std::size_t room=258+trial%129;
        output.assign(room+2,0xa5);
        r=m2inflate35::run({compressed.data()+1,compressed.size()-1,static_cast<std::uint32_t>(compressed[0]>>3),5},
            output.data()+1,room,0,
            reinterpret_cast<const std::uint8_t*>(literals.data()),9,
            reinterpret_cast<const std::uint8_t*>(distances.data()),5,32768);
        assert(r.stop==m2inflate35::Stop::bounds && r.produced<=room);
        assert(std::equal(output.begin()+1,output.begin()+1+r.produced,original.begin()));
        assert(output.front()==0xa5 && output.back()==0xa5);
    }
    std::puts("V39: 512 independent zlib fixed-stream and constrained-output checks passed");
}
