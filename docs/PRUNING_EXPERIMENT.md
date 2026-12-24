# Alpha-Beta Pruning Experiment (Issue #26)

Comparison of **nodes searched per move** and **wall-clock time** at fixed **depth 3** across **24 deterministic Quoridor positions** (8 Opening, 8 Mid-game, 8 Late-game), with identical move ordering and wall pruning (`time_limit=None`).

![Alpha-Beta Pruning Comparison](../experiments/results/pruning_comparison.png)

## Overall Summary

| Search Mode | Mean Nodes/Move | Median Nodes/Move | Node Reduction vs. No AB | Mean Time/Move (s) | Speedup |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Without Alpha-Beta | 45,222.0 | 44,153.0 | — | 6.332s | 1.00× |
| **With Alpha-Beta** | **1,566.6** | **1,568.5** | **-96.5%** | **0.252s** | **25.09×** |
| **Alpha-Beta + Zobrist TT** | **1,508.4** | **1,520.5** | **-96.7%** | **0.118s** | **53.50×** |

## Per-Position Results

Full CSV: [`experiments/results/pruning_experiment.csv`](../experiments/results/pruning_experiment.csv)

| # | Phase | Plies | Walls | No AB Nodes | AB Nodes | AB+TT Nodes | AB Reduction | AB Speedup |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | opening | 0 | 0 | 64,185 | 1,679 | 1,679 | -97.4% | 33.53× |
| 2 | opening | 2 | 0 | 64,144 | 1,676 | 1,676 | -97.4% | 31.44× |
| 3 | opening | 1 | 0 | 63,602 | 1,626 | 1,626 | -97.4% | 32.73× |
| 4 | opening | 3 | 2 | 63,467 | 1,626 | 1,626 | -97.4% | 32.45× |
| 5 | opening | 2 | 2 | 52,505 | 1,404 | 1,404 | -97.3% | 28.76× |
| 6 | opening | 2 | 1 | 63,419 | 1,626 | 1,626 | -97.4% | 32.15× |
| 7 | opening | 4 | 3 | 60,481 | 1,687 | 1,687 | -97.2% | 25.50× |
| 8 | opening | 3 | 1 | 64,890 | 1,685 | 1,612 | -97.4% | 33.59× |
| 9 | midgame | 14 | 8 | 37,634 | 1,589 | 1,547 | -95.8% | 21.10× |
| 10 | midgame | 10 | 4 | 45,511 | 1,902 | 1,901 | -95.8% | 14.60× |
| 11 | midgame | 15 | 7 | 65,303 | 2,425 | 2,425 | -96.3% | 24.32× |
| 12 | midgame | 10 | 7 | 42,795 | 1,303 | 1,354 | -97.0% | 23.12× |
| 13 | midgame | 13 | 8 | 19,585 | 1,079 | 1,079 | -94.5% | 18.47× |
| 14 | midgame | 11 | 5 | 34,186 | 1,198 | 1,231 | -96.5% | 25.13× |
| 15 | midgame | 15 | 6 | 88,030 | 3,603 | 2,592 | -95.9% | 20.86× |
| 16 | midgame | 12 | 9 | 32,191 | 1,322 | 1,357 | -95.9% | 20.98× |
| 17 | lategame | 22 | 13 | 11,991 | 900 | 900 | -92.5% | 15.02× |
| 18 | lategame | 18 | 8 | 27,912 | 1,548 | 1,494 | -94.5% | 18.77× |
| 19 | lategame | 28 | 16 | 24,756 | 1,494 | 1,322 | -94.0% | 15.32× |
| 20 | lategame | 20 | 11 | 23,574 | 1,345 | 1,325 | -94.3% | 17.65× |
| 21 | lategame | 23 | 12 | 85,408 | 2,426 | 2,392 | -97.2% | 29.34× |
| 22 | lategame | 18 | 14 | 26,077 | 1,176 | 1,257 | -95.5% | 21.42× |
| 23 | lategame | 20 | 8 | 10,345 | 293 | 216 | -97.2% | 33.49× |
| 24 | lategame | 25 | 13 | 13,336 | 986 | 874 | -92.6% | 14.96× |
