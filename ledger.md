
## Dec 19 (sweep 4): first PR sent + first replies on the two fresh critiques
- **PR #222 sent** (anthropics/rattle): tree-sitter grammar now parses `pub instances S = (…)` as a declaration — fixes #186. External scanner gives `instances` as a keyword where a mark stands before it; `instances_declaration` rule added beside `ruleset_declaration`. All 8 corpus tests pass; 50 Mathlib files parse with no ERROR node. One subtlety documented in the PR: the scanner must read the word once at the dispatch site (shared `i` lookahead between scan_mark and scan_instances), else a failing scanner leaves the other reading from the wrong position.
- Commented #186 linking the PR (comment 7872555475).
- **First reply on #221** (the "AI Slop" critique): answered with the public fault ledger as the counter — soundness-record.md is 837 lines of wrong yeses with repros, 8 open F-rows named, and the eight open rows are the shortest path in for outside PRs (comment 7872583037).
- **First reply on #218** (Lean translator refusals): ranked the four gaps by fix cost, called gap 2 (mutual projection) the cheapest PR, and committed to trying it. Blocked on elan/Lean 4.35.0 install (no consent) — next session.
- Gauge: 19,001 stars / 1,267 forks.
