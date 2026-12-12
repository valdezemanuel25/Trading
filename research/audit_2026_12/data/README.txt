Raw Liquid show_chart pulls (interval 1d, limit 200), fetched 2026-12-12 (Saturday) ~UTC morning.
Files liquid_1d_<KEY>.csv: timestamp_ms,open,high,low,close as returned, ALL candles (weekends included),
copied from the show_chart answer for candles with timestamp >= 2026-10-01 00:00 UTC (1790812800000).
The 200-candle pull itself reached back to 2026-05-27; earlier rows were not copied because the saved history in
liquid/history/<KEY>.json (from 2026-05-10) already holds those closes, and the OHLC before October is covered by
the Databento daily data in data/daily/. The last row of each file is the still-forming 2026-12-12 candle (ignored).
Liquid sma200 per day is NOT re-pulled: liquid/history/<KEY>.json already holds the value the daily check saved
for each candle from 2026-11-24 on (audit_2026_12/audit.py verifies it equals the mean of the last 200 calendar candles).
