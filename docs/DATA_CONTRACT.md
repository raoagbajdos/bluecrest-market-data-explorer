# Data contract
The committed demo is synthetic, seeded by scripts/generate_data.py. Fields: date (ISO calendar day), symbol (fictional uppercase identifier), close (positive finite price in currency units; the demo GBP values are pounds, never pence), volume (non-negative integer instrument units), currency (three-letter code). All instruments share one currency; no implicit FX conversion. No dividends or corporate action adjustment is supplied: percentage price change is not total return.

The shared loader requires exactly five columns, valid dates, nonempty data, no missing values, no duplicate symbol/date pairs, finite positive prices and finite integer volumes. Limits are 5 MB and 50,000 rows. It sorts symbol then date and hashes raw file bytes. File changes produce a new identity. UI reads fresh bytes on rerun rather than keeping an unkeyed stale cache.

Selected calculations use only observations inside the inclusive selected window. Different coverage is retained per instrument and effective dates/counts are returned; comparisons are not silently aligned or filled. Consecutive observation returns use p[t]/p[t-1]-1. Rebasing is p[t]/p[first]*100. Moving average requires a full requested observation window. Drawdown is p[t]/max(p[0:t])-1; maximum drawdown is the minimum. Historical volatility is sample standard deviation of simple returns (ddof=1), multiplied by sqrt(252). Missing trading dates are not inserted; 252 daily observations per year is an assumption, not an inferred frequency.

For 100,110,99, returns are +10% and -10%, period change -1%, drawdown [0,0,-10%], and annualised volatility sqrt(0.02)*sqrt(252)*100 percent. One observation cannot establish period change/drawdown; fewer than two returns cannot establish sample volatility. Unavailable metrics are null with warnings, never zero.

## Metadata and time semantics (`historical-daily-v1`)

`symbol` identifies a fictional instrument, not a Kubernetes Pod or trading desk.
Its pattern is `[A-Z][A-Z0-9_]{0,15}`. `currency` is one shared three-letter uppercase
code; price units follow that currency (the committed GBP sample uses pounds,
not pence). Currency codes are syntactically checked, not validated against an
external currency registry. Raw unadjusted close means no dividends, splits or FX
adjustments are inferred. The configured source is explicitly synthetic; replacing
bytes does not establish provenance of an external feed.

Dates must be exactly `YYYY-MM-DD` and valid calendar days. A date identifies a
historical observation/session day. It is stored as a timezone-naive day because
no exchange session timezone or intraday timestamp is supplied; the loader does
not invent a UTC instant or exchange close time. `Snapshot.loaded_at` records a
separate timezone-aware UTC retrieval instant. The clock can be injected as a
keyword argument for deterministic tests; a naive clock result is rejected.
The historical observation range and load time answer different questions.

Raw CSV bytes remain untouched on success or failure. Required fields cannot be
missing or non-finite, ambiguous dates and duplicate observations are rejected,
and ordering is normalized only in the in-memory frame. SHA-256 identifies exact
source bytes, so even ordering-only changes create a different snapshot identity.
`source_path` is trusted ingestion configuration and never an accepted model tool
argument. `describe` supplies contract/convention metadata and an evidence hash;
load time is deliberately excluded from that hash so parent and MCP subprocess
loads of identical bytes produce the same deterministic evidence.

There is **no expected-update deadline** for this historical snapshot. Old dates
are not an unhealthy feed. No simulated replay clock, freshness alert, scheduled
batch report, or live market feed is implemented. Adding one requires an explicit
update policy and a separate simulated/source observation clock; retrieval time
must not substitute for either. Telemetry sample staleness is a separate policy.

Finite input values can still overflow floating-point ratios or variance. Shared
analytics reject non-finite derived values before successful evidence, and chart
transforms report overflow visibly; they never repair the original prices or turn
missing results into zero. `tests/test_dataset_metadata.py` checks exact dates,
UTC load times, unchanged bytes and load-independent evidence. Existing analytics,
MCP and UI tests exercise the shared calculation path. The frozen Snapshot wraps a
mutable DataFrame: callers must treat it as immutable; cached service results are
returned as copies.
