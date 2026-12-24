# Tournament Results & Win-Rate Analysis (Issue #28)

Generated from real match data in [`experiments/results/tournament.csv`](../experiments/results/tournament.csv) (**46 completed games**, **0 illegal moves**). Re-run `python -m experiments.tournament_charts` anytime after additional tournament games are appended.

![Tournament Win Rates](../experiments/results/tournament_win_rates.png)

## Win-Rate Table

| Pairing (A vs B) | Games | A Wins | B Wins | Draws | A Win % | B Win % | Avg Plies | B Max Move (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `greedy_vs_hard` (greedy vs hard) | 13 | 0 | 13 | 0 | 0.0% | **100.0%** | 16.5 | 1.996s |
| `greedy_vs_medium` (greedy vs medium) | 13 | 0 | 13 | 0 | 0.0% | **100.0%** | 15.5 | 13.823s |
| `medium_vs_hard` (medium vs hard) | 7 | 2 | 5 | 0 | 28.6% | **71.4%** | 73.4 | 2.010s |
| `random_vs_hard` (random vs hard) | 13 | 0 | 13 | 0 | 0.0% | **100.0%** | 20.6 | 2.002s |

## Strength Targets Check

| Target | Games | Observed | Goal | Status |
| :--- | ---: | ---: | ---: | :---: |
| Hard vs Random | 13 | **100.0%** | >= 90% | MET |
| Hard vs Greedy (Easy) | 13 | **100.0%** | >= 70% | MET |

> All strength targets are currently **MET** on the recorded games (no extra tuning round required unless full 50-game totals drop below target).
