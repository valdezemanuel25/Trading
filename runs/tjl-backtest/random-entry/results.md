# The breakout against random entry times: results

**The breakout adds nothing that matters.** Breakouts minus random entries: +0.012 (-0.018 to +0.045)R a trade.

8,162 watched stock-days. Ranges are 95%.

| Entries | Number | Average R |
|---|---|---|
| Breakouts, as the bot buys them | 1,488 | -0.030 (-0.067 to +0.008) |
| Same stocks, random entries | 68,609 | -0.042 (-0.066 to -0.020) |
| Same stocks, any minute 10:00-15:25 | 39,216 | -0.039 (-0.055 to -0.024) |
| Other watched stocks, same minute as a breakout | 24,344 | -0.020 (-0.055 to +0.016) |
| Knows the future: before a later breakout | 9,073 | +0.269 (+0.227 to +0.312) |

| Breakouts minus | R a trade |
|---|---|
| Same stocks, random entries | +0.012 (-0.018 to +0.045) |
| Same stocks, any minute 10:00-15:25 | +0.009 (-0.023 to +0.042) |
| Other watched stocks, same minute as a breakout | -0.010 (-0.040 to +0.022) |
| Random entries, 2024 only | +0.062 (-0.000 to +0.127) |
| Random entries, 2025 only | -0.018 (-0.066 to +0.027) |
| Random entries, 2026 only | +0.012 (-0.037 to +0.063) |
| Random entries, version A | +0.012 (-0.021 to +0.049) |
| Random entries, version B | +0.012 (-0.016 to +0.041) |

## Does the tool work?

- Largest difference from the replay's own breakout trades: 0.0005R (limit 0.002R).
- Entries that know the future minus random entries: +0.311 (+0.273 to +0.350)R (must be wholly above zero).
- Breakouts whose first 5 minutes also touched the stop, counted as not stopped like in the replay: 0.
