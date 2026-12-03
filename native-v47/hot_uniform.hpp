#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace m2vk::work {
// The owning frame retains the actual descriptor map and all lifetimes.
// This optional accelerator holds only exact keys and non-owning handles.
template<class Handle, std::size_t Slots=128>
class HotUniformSets {
    static_assert(Slots && (Slots & (Slots-1)) == 0);
public:
    using Key=std::array<std::uint32_t,4>;
private:
    struct Entry { Key key{}; Handle handle{}; };
    std::array<Entry,Slots> entries{};
    static std::size_t slot(const Key& k) {
        const std::uint64_t a=(std::uint64_t(k[0])<<32)|k[1];
        const std::uint64_t b=(std::uint64_t(k[2])<<32)|k[3];
        const auto h=a*0x9e3779b185ebca87ull ^ b*0xc2b2ae3d27d4eb4full;
        return std::size_t((h^(h>>32)^(h>>17)) & (Slots-1));
    }
public:
    Handle find(const Key& key) const {
        const auto& e=entries[slot(key)];
        return e.handle && e.key==key ? e.handle : Handle{};
    }
    void remember(const Key& key,Handle handle) {
        entries[slot(key)]={key,handle};
    }
    void clear() {
        for(auto& e:entries)e.handle=Handle{};
    }
    // releaseUploadPage erases every descriptor referencing this index.
    // Invalidate before any Vulkan free, even if a later free fails.
    void forgetPage(std::uint32_t page) {
        for(auto& e:entries)
            if(e.handle && (e.key[0]==page || e.key[2]==page))
                e.handle=Handle{};
    }
};
}
