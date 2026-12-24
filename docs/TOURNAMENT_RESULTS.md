# Tournament Results & Win-Rate Analysis (Issue #28)

Generated from real match data in [`experiments/results/tournament.csv`](../experiments/results/tournament.csv) (**200 completed games**, **0 illegal moves**). Re-run `python -m experiments.tournament_charts` anytime after additional tournament games are appended.

![Tournament Win Rates](../experiments/results/tournament_win_rates.png)

## Win-Rate Table

| Pairing (A vs B) | Games | A Wins | B Wins | Draws | A Win % | B Win % | Avg Plies | B Max Move (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `greedy_vs_hard` (greedy vs hard) | 50 | 0 | 50 | 0 | 0.0% | **100.0%** | 15.3 | 1.998s |
| `greedy_vs_medium` (greedy vs medium) | 50 | 0 | 50 | 0 | 0.0% | **100.0%** | 16.9 | 27.858s |
| `medium_vs_hard` (medium vs hard) | 50 | 28 | 22 | 0 | 56.0% | **44.0%** | 72.7 | 2.022s |
| `random_vs_hard` (random vs hard) | 50 | 0 | 50 | 0 | 0.0% | **100.0%** | 24.9 | 2.015s |

## Strength Targets Check

| Target | Games | Observed | Goal | Status |
| :--- | ---: | ---: | ---: | :---: |
| Hard vs Random | 50 | **100.0%** | >= 90% | MET |
| Hard vs Greedy (Easy) | 50 | **100.0%** | >= 70% | MET |

> All strength targets are currently **MET** on the recorded games (no extra tuning round required unless full 50-game totals drop below target).
