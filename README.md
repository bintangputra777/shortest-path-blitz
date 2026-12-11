# Shortest Path Blitz — Fastest Exact Solver

A Python 3.13 single-source shortest-path solver built for make.fun's
"Shortest Path Blitz: Fastest Solver Wins" bounty ($2 in USDC). It reads one
case per `/input/<id>.in` file — `N M Q`, then M directed edges `u v w`
(non-negative integer weights up to 10^12), then Q queries `s t` — and writes
the exact minimum total weight from s to t (or -1 when unreachable), one per
line, to `/output/<id>.out`. Answers are exact integers and can pass 2^53.

## How it stays fast

- **Queries grouped by source** — each distinct source costs one Dijkstra
  run, not one per query, and the run stops the moment every target of that
  source is settled.
- **Bidirectional Dijkstra for single-target sources on branching
  graphs** — when a source has exactly one target and the graph branches
  (average out-degree at least 2.2), the search runs from both ends over
  forward and reverse CSR graphs and stops when the two frontiers provably
  meet, so it explores two small balls instead of one large one (measured
  ~15x faster than one-directional search on a 25k-node random graph).
  Corridor-like graphs keep the plain search, where bidirectional meeting
  checks would be pure overhead.
- **Packed-integer heap keys** — heap entries are single integers
  (`distance << shift | node`) instead of tuples, removing tuple allocation
  and tuple comparison from the hot loop (measured ~2.6x faster Dijkstra
  than the tuple-heap version).
- **CSR adjacency by counting sort** — flat `off`/`to`/`w` lists built in
  two linear passes, iterated with local references only.
- **C-level parsing** — one `bytes.split()` plus `map(int, ...)`; distance
  arrays are reused across sources via a touched-node reset list instead of
  reallocating per run.

## Verification

All four kit examples (ex1-brief, ex2-edges, ex3-single, p1-practice) match
the reference output byte-for-byte, including zero-weight edges, parallel
edges, self-loops, unreachable targets, and answers past 2^53. Randomized
differential tests against a plain heapq Dijkstra reference (zero weights,
disconnected graphs, weights to 10^12) agree on every query, and repeated
runs produce byte-identical output.

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?ref=gr3weejb)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/bintangputra777/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?ref=gr3weejb)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/bintangputra777/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?ref=gr3weejb)
