# V103 StreamingCPU

Cumulative integration repair: V50 already implements single-string normalization and V52 already gates I/O clocks and counters while preserving read errno. Reapplying the original V103 rewrites was redundant and failed in CI run 47289623733. The engine now keeps both existing implementations, adding only the optional io_stats=1 gate without removing cpu_profile support. The V103 helper tests remain for reference; they do not prove host integration. No new device performance measurement.
