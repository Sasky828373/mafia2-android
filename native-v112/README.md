# V112 WorkAudit

Cumulative follow-up to V104–V111, no quality or FPS limit changes.

- V107 small uniform updates keep the existing all-equal fast path and coalesced 16-byte writes; clean registers closing a dirty run are no longer compared twice.
- V109 retirement uses a deque and pops only retired prefix entries instead of shifting the remaining live entries. Same delay, lock, frame arithmetic, release order and pointer ownership. Existing regression now also checks deque prefix removal.
- V112 computes immutable shader input hashes before the shared cache mutex, preserving exact input comparison, on-disk hash/checksum and validation. This can reduce lock hold time when shaders are created concurrently.
- V111 diagnostic output uses actual newline separators for sampled uniform records.
- Repository audit inventories every tracked file and both source ZIP member lists, checks Python/Bash/XML syntax, archive CRC and PNG signature, and records UTF-8 checks. C/C++ and Java checks in that report are encoding-only; compilation/integration tests remain separate. The audit is report-only, not a proof of semantic correctness.

Work-count examples, not measured device utilization: removing 10 entries from a queue of 100 avoids shifting the remaining 90 entries; alternating changed/unchanged registers in a 256-byte example can avoid up to 8 duplicate 16-byte comparisons after the full compare. GPU shader instructions, resolution, shadows, textures, synchronization and draw output are unchanged. No whole-device CPU/GPU/temperature improvement is claimed without comparable S26 Ultra measurements. No forced UBWC or pre-rotation changes.
