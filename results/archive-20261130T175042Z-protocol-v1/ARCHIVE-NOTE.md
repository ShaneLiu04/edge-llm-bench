# Archive: protocol v1 results

Archived on 2026-11-30 when bench-protocol v1 → v2 landed.

These directories were produced under **protocol v1** (30 warm samples,
P50/P99, no percentile validity thresholds). Protocol v2 raised the warm
sample default to 100, added P95, and — the actual reason for the bump —
established that a labeled P99 needs n ≥ 100 and a labeled P95 needs n ≥ 20,
because below those sizes the nearest-rank index lands on the maximum:
every "P99" in the archived REPORT.md **is the maximum of 30 samples**,
the same number under two names (seventh-critique finding G1).

**v1 and v2 numbers are not comparable.** These files are kept verbatim,
unedited, per PROTOCOL.md §13 rule 2 (samples are never deleted; archiving
is the only permitted move).
