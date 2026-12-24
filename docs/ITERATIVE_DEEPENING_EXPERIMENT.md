# Iterative Deepening Depth Experiment (Issue #27)

Measured deepest fully completed search depth within a **2.0-second deadline** across **30 non-trivial Quoridor positions** (Opening, Mid-game, Late-game).

![Iterative Deepening Depth Chart](../experiments/results/iterative_deepening_depth.png)

## Overall Summary

| Configuration | Mean Depth | Median Depth | Min / Max Depth | Mean Nodes/Move | Max Move Time |
| :--- | ---: | ---: | :---: | ---: | ---: |
| **Hard (Alpha-Beta)** | **4.07** | 4.0 | 4 / 5 | 10,835 | 1.991s |
| **Hard (Alpha-Beta + Zobrist TT)** | **4.10** | 4.0 | 4 / 6 | 11,545 | 1.998s |

## Average Depth by Game Phase

| Phase | Positions | AB Mean Depth | AB+TT Mean Depth | AB Mean Nodes | AB+TT Mean Nodes |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Opening | 10 | 4.00 | 4.00 | 8,426 | 11,437 |
| Mid-game | 10 | 4.00 | 4.00 | 11,229 | 12,710 |
| Late-game | 10 | 4.20 | 4.30 | 12,851 | 10,486 |

## Per-Position Results

Full CSV: [`experiments/results/iterative_deepening.csv`](../experiments/results/iterative_deepening.csv)

| # | Phase | Plies | Walls | AB Depth | AB Nodes | AB Time (s) | AB+TT Depth | AB+TT Nodes | AB+TT Time (s) |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | opening | 0 | 0 | 4 | 8,256 | 1.986 | 4 | 11,232 | 1.983 |
| 2 | opening | 2 | 0 | 4 | 8,832 | 1.984 | 4 | 13,632 | 1.981 |
| 3 | opening | 1 | 0 | 4 | 8,512 | 1.986 | 4 | 12,384 | 1.982 |
| 4 | opening | 3 | 2 | 4 | 8,448 | 1.991 | 4 | 12,064 | 1.984 |
| 5 | opening | 2 | 2 | 4 | 8,288 | 1.986 | 4 | 9,856 | 1.988 |
| 6 | opening | 2 | 1 | 4 | 8,288 | 1.989 | 4 | 12,384 | 1.981 |
| 7 | opening | 4 | 3 | 4 | 8,128 | 1.991 | 4 | 11,360 | 1.983 |
| 8 | opening | 3 | 1 | 4 | 8,672 | 1.988 | 4 | 9,056 | 1.983 |
| 9 | opening | 3 | 2 | 4 | 8,320 | 1.987 | 4 | 10,496 | 1.981 |
| 10 | opening | 4 | 2 | 4 | 8,512 | 1.986 | 4 | 11,904 | 1.981 |
| 11 | midgame | 16 | 8 | 4 | 12,896 | 1.980 | 4 | 9,728 | 1.984 |
| 12 | midgame | 10 | 5 | 4 | 11,200 | 1.989 | 4 | 10,464 | 1.981 |
| 13 | midgame | 13 | 8 | 4 | 12,768 | 1.983 | 4 | 15,904 | 1.982 |
| 14 | midgame | 9 | 5 | 4 | 8,320 | 1.985 | 4 | 13,536 | 1.984 |
| 15 | midgame | 11 | 4 | 4 | 12,416 | 1.984 | 4 | 14,048 | 1.981 |
| 16 | midgame | 14 | 8 | 4 | 10,944 | 1.980 | 4 | 11,232 | 1.982 |
| 17 | midgame | 16 | 11 | 4 | 10,432 | 1.983 | 4 | 11,552 | 1.985 |
| 18 | midgame | 9 | 6 | 4 | 8,896 | 1.983 | 4 | 14,464 | 1.983 |
| 19 | midgame | 13 | 7 | 4 | 10,208 | 1.983 | 4 | 13,664 | 1.981 |
| 20 | midgame | 16 | 6 | 4 | 14,208 | 1.983 | 4 | 12,512 | 1.982 |
| 21 | lategame | 19 | 10 | 4 | 9,120 | 1.983 | 4 | 8,096 | 1.985 |
| 22 | lategame | 22 | 12 | 4 | 14,144 | 1.982 | 4 | 11,168 | 1.982 |
| 23 | lategame | 21 | 11 | 4 | 13,312 | 1.982 | 4 | 8,000 | 1.998 |
| 24 | lategame | 21 | 12 | 4 | 10,848 | 1.982 | 4 | 10,592 | 1.981 |
| 25 | lategame | 25 | 11 | 5 | 16,448 | 1.982 | 6 | 11,584 | 1.989 |
| 26 | lategame | 20 | 11 | 4 | 15,776 | 1.984 | 4 | 11,904 | 1.985 |
| 27 | lategame | 18 | 10 | 4 | 10,848 | 1.987 | 4 | 8,256 | 1.981 |
| 28 | lategame | 22 | 8 | 5 | 15,936 | 1.982 | 5 | 11,424 | 1.983 |
| 29 | lategame | 27 | 17 | 4 | 7,008 | 1.981 | 4 | 11,840 | 1.980 |
| 30 | lategame | 22 | 12 | 4 | 15,072 | 1.983 | 4 | 12,000 | 1.984 |
