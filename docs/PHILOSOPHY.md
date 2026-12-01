# Measurement philosophy

This project has one product: numbers you can trust on a machine you don't
control. Everything below is enforced by code, tests, or review — not by
good intentions.

## 1. Every number is traceable

Every percentile in every report is derived from a recorded per-request
sample (`samples.jsonl`). Nothing is averaged away, smoothed, or regenerated
by hand. A number that cannot be traced to samples is a bug; a number that
cannot be re-derived from them is a lie.

## 2. The noise floor adjudicates

Run-to-run spread on the same machine is the noise floor. A cross-model
delta smaller than the floor is **noise wearing a finding's clothes** and is
reported as such (`WITHIN NOISE`). "Resolves" is reserved for deltas that
exceed the floor. The comparison tool makes this call mechanically —
authors do not get to eyeball significance.

## 3. Provenance or it didn't happen

Every run records the engine binary's SHA-256 and build fingerprint, the
model file's SHA-256, the exact launch command, the device fingerprint and
the protocol version. A number without provenance is not comparable to
anything and does not ship.

## 4. Zero fabrication, including by omission

If the GPU never appeared, there are no GPU numbers. If a probe failed, the
failure count is in the summary. If something was not tested on this
machine, the docs say **[not verified on this machine]**. Interpretation is
labeled interpretation; measurement is measurement.

## 5. Provisional by default

Single-run arms and unreplicated findings are marked provisional. Claims
get promoted to findings only by replication across runs (and, for
cross-device claims, by same-binary control arms — never by comparing
numbers from different engine builds).

## 6. Protocol versions are semantic

When measurement semantics change, the protocol version bumps and old data
is archived in place — never edited, never deleted. Comparability is a
promise: v2 data remains interpretable as v2 data.

## 7. Negative results are results

"GPU is 3.6–4.8× slower than CPU on this stack" shipped as a headline, not
as a footnote. A benchmark tool that only publishes wins is marketing.
