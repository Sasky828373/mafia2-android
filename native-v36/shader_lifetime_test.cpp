#include "mojoshader.h"

#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <unordered_set>
#include <vector>

namespace {

struct Allocations {
    std::unordered_set<void*> live;
    unsigned count = 0;
};

void* MOJOSHADERCALL allocate(int bytes, void* context) {
    auto& allocations = *static_cast<Allocations*>(context);
    auto* memory = std::malloc(bytes ? bytes : 1);
    if (memory) {
        assert(allocations.live.insert(memory).second);
        ++allocations.count;
    }
    return memory;
}

void MOJOSHADERCALL release(void* memory, void* context) {
    if (!memory)
        return;
    auto& allocations = *static_cast<Allocations*>(context);
    assert(allocations.live.erase(memory) == 1);
    std::free(memory);
}

const MOJOSHADER_parseData* parse(const std::vector<std::uint32_t>& tokens,
                                 Allocations& allocations) {
    return MOJOSHADER_parse(MOJOSHADER_PROFILE_SPIRV, nullptr,
        reinterpret_cast<const unsigned char*>(tokens.data()), tokens.size() * sizeof(tokens[0]),
        nullptr, 0, nullptr, 0, allocate, release, &allocations);
}

}

int main() {
    // vs_3_0 with two declared inputs and repeated reads from each input.
    std::vector<std::uint32_t> vertex{
        0xfffe0300, 0x0200001f, 0x80000000, 0x900f0000,
        0x0200001f, 0x80000005, 0x900f0001,
        0x0200001f, 0x80000000, 0xe00f0000,
        0x0200001f, 0x80000005, 0xe00f0001,
    };
    for (unsigned i = 0; i < 32; ++i)
        vertex.insert(vertex.end(), {0x02000001, 0xe00f0000, 0x90e40000,
                                     0x02000001, 0xe00f0001, 0x90e40001});
    vertex.push_back(0x0000ffff);
    const std::vector<std::uint32_t> pixel{
        0xffff0300, 0x0200001f, 0x80000005, 0x900f0000,
        0x02000001, 0x800f0800, 0x90e40000, 0x0000ffff,
    };

    Allocations allocations;
    const auto* vs = parse(vertex, allocations);
    const auto* ps = parse(pixel, allocations);
    assert(vs && !vs->error_count && ps && !ps->error_count);
    const MOJOSHADER_vertexAttribute attributes[] = {
        {MOJOSHADER_USAGE_POSITION, MOJOSHADER_VERTEXELEMENTFORMAT_VECTOR4, 0},
        {MOJOSHADER_USAGE_TEXCOORD, MOJOSHADER_VERTEXELEMENTFORMAT_BYTE4, 0},
    };
    const int patchSize = MOJOSHADER_linkSPIRVShaders(vs, ps, attributes, 2);
    assert(patchSize > 0 && vs->output_len > patchSize && ps->output_len > patchSize);
    const auto compiledAllocations = allocations.count;
    MOJOSHADER_freeParseData(ps);
    MOJOSHADER_freeParseData(vs);
    assert(allocations.live.empty());

    vertex.back() = 0xffffffffu;
    const auto* invalid = parse(vertex, allocations);
    assert(invalid && invalid->error_count);
    MOJOSHADER_freeParseData(invalid);
    assert(allocations.live.empty());
    std::printf("Shader compile and link used %u allocations with no outstanding fixups. Failed-parse cleanup passed.\n",
                compiledAllocations);
}
