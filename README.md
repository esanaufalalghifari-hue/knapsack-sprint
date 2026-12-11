# knapsack-sprint

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/esanaufalalghifari-hue/knapsack-sprint/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/esanaufalalghifari-hue/knapsack-sprint/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack solver in Python 3.13 (standard library only). For each case it picks the cheapest exact method the case's bounds allow: if every usable item fits it sums the values; for at most 30 items it runs meet in the middle; otherwise it runs a SWAR (SIMD Within A Register) dynamic program over capacities or over values, packing the whole DP row into one Python integer so every lane updates at once with C-level bigint operations. Every answer is the exact optimal integer value.

## Run it

```sh
MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

The program reads the batch of cases from `$MAKEFUN_INPUT_DIR/<id>.in` (first line T, then per case N and W followed by N lines of weight and value) and writes one maximum total value per case to `$MAKEFUN_OUTPUT_DIR/<id>.out`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=m8gf61qn&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
