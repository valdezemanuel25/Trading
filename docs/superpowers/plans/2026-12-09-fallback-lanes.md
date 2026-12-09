# Fallback lanes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On days the main rules leave a slot empty, trade narrow fallback names at quarter size; each fallback lane
moves to full size or switches off by its own record.

**Architecture:** A pure module `tjl/lanes.py` (lane of a near-miss name, a lane's record and status from a list of
trades). `tjl/morning.py` evaluates near-miss names and fills the final list in lane order; `tjl/trigger.py` sizes by
the row's lane factor. `tjlbot/engine.py` computes statuses from `book.json` at 9:15, adds the 11:00 `next` name, tags
trades; `tjlbot/report.py` shows the lane note and a lanes table.

**Tech Stack:** Python stdlib, pytest; engine tests on `tests/fake_alpaca.py`.

**Spec:** `docs/superpowers/specs/2026-12-09-fallback-lanes-design.md`

## Global Constraints
- Lane order: `core`, `gap2`, `below200`, `adr25`, `next`. Fallback lanes: the last four.
- Trial factor 0.25; 10 closed real trades to judge; earned at average >= +0.2R (factor 1.0); off at <= -0.3R (factor 0).
- `below200`: daily screen fails only "below 200d" / "no 200d SMA"; gap >= 3% and premarket RVOL >= 5.
- `adr25`: daily screen fails only "ADR20 < 3%" with ADR20 >= 2.5%; gap >= 3% and premarket RVOL >= 1.5.
- `next`: at 11:00 with no trade yet today, the first ranked `core`/`gap2` name not in the final list joins it.
- Fallback names are graded Normal at most. All existing caps unchanged. Thresholds in `tjl/config.py`.
- `LANE_SINCE` in config: per lane, only trades on/after that date count (how the user turns an off lane back on).

## Review Focus
- A lane whose trades are all still open: status stays trial (only closed trades count).
- Quarter size rounding to 0 shares: no order, a "setup not taken" event that names the size.
- An afternoon job restart after the 11:00 `next` add: the name keeps lane `next` (saved in morning.json).
- A near-miss name with no premarket bars: skipped, as step-1 names are.
- Trades from before this change (no `lane` field) count as `core`.

---

### Task 1: `tjl/lanes.py` + config
- Produces: `near_lane(m: dict) -> str | None`, `record(trades: list, lane: str) -> dict(n, wins, avg_r, pnl)`,
  `status(rec: dict) -> dict(rec + status, factor)`, `statuses(trades: list) -> {lane: status dict}` for the fallback lanes.
- Tests (`tests/test_tjl.py`): near_lane for each fail set; record ignores open trades and old-dated trades per LANE_SINCE;
  status trial (<10), earned (avg 0.25), off (avg -0.35), trial (avg 0.0), and drop back from earned.

### Task 2: morning lanes
- `morning.run(..., lanes=None)`; rows get `lane`, `lane_status`, `lane_factor`, `tradable`; near-miss rows in
  `fallback_rows` (finals also in `rows`/`all_rows`); `ranked` = tradable tickers in order; final = core first, then
  fallback lanes in order, skipping lanes with status off.
- Tests: below200 / adr25 fill an empty slot only; core keeps both slots; RVOL condition; off lane skipped; ranked.

### Task 3: trigger sizing
- `trigger.run` blocks on `tradable` (falls back to `core`); non-core lanes grade Normal; risk x `lane_factor`; st has
  lane fields; zero-share size is a block with the amount. Lane note in Notion Notes replaces the gap-fallback note.
- Tests: quarter risk; A+ boxes still Normal; note text; zero shares blocked.

### Task 4: engine + report
- 9:15: statuses from the book, `lane status` event on change, `daily["lanes"]`; near-miss names fetched; 11:00 `next`
  add saved to morning.json; trade `lane`; report lanes table and tags; alert lists lane changes.
- Tests: premarket picks a below200 name at quarter risk; next-in-line at 11:00; report table.

### Task 5: docs
- Rules doc Decisions, `docs/tjl-bot.md` section, spec status.
