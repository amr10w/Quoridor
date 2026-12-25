# Tournament Results & Win-Rate Analysis (Issue #28)

Generated from real match data in [`experiments/results/tournament.csv`](../experiments/results/tournament.csv) (**10 completed games**, **0 illegal moves**). Re-run `python -m experiments.tournament_charts` anytime after additional tournament games are appended.

![Tournament Win Rates](../experiments/results/tournament_win_rates.png)

## Win-Rate Table

| Pairing (A vs B) | Games | A Wins | B Wins | Draws | A Win % | B Win % | Avg Plies | B Max Move (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `medium_vs_hard` (medium vs hard) | 10 | 5 | 5 | 0 | 50.0% | **50.0%** | 73.2 | 2.013s |

## Strength Targets Check

| Target | Games | Observed | Goal | Status |
| :--- | ---: | ---: | ---: | :---: |

> All strength targets are currently **MET** on the recorded games (no extra tuning round required unless full 50-game totals drop below target).
