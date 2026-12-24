# Changelog

## 0.18.0 — 2026-12-24

First public release, in English.

- Three modes: review, writing and diagnosis of "the agent does not see a rule".
- `scripts/check_agents_md.py` measures the files and finds broken links, dead paths, oversized Codex chains,
  unpaired `CLAUDE.md` files, author paths and secrets. `scripts/score.py` computes the score.
- A checklist of 17 rules with sources, and facts about 13 clients.
- Fixes are applied only with consent and compared with the old text, so that no rule is lost.
