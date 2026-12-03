# V46 NativeHeap

The existing native guest heap used a linear search across 40 size classes. V46 computes the first 16 classes directly and uses binary search for the rest. The class list is immutable after InitGuestMemory; class selection takes place before the allocation mutex. It does not change size classes, free-list order or allocated block addresses for valid requests. It adds overflow rejection before page rounding and heap header addition, checks reallocation headers, and avoids a null write on failed GuestStrdup.

The native octree walk now visits set child bits directly in the same increasing order and reuses the parent hash plus precomputed child offsets. All guest loads, collision-chain checks, child stack order and visibility results stay unchanged. No GPU work or graphics settings are removed.

The helper test was executed locally using C++17 and undefined-behavior sanitizer: all small sizes 0..100000, 100000 randomized size/page/hash cases, extreme page sizes and exact child order passed. The same test is required in CI. Full APK/device tests remain pending. V39–V45 are retained; full native PhysX/engine source replacement remains open.