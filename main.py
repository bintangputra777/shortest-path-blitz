#!/usr/bin/env python3
"""Shortest Path Blitz: exact single-source shortest paths, fastest wins.

Reads one case per /input/<id>.in file (N M Q, then M directed edges u v w,
then Q queries s t) and writes one exact distance (or -1) per query line to
/output/<id>.out. Weights are non-negative integers up to 10^12; answers are
exact Python integers (they can pass 2^53).

Method: queries are grouped by source, so each distinct source costs one
Dijkstra run over a CSR graph, stopping as soon as every target of that
source is settled. Sources with a single target use bidirectional Dijkstra
over forward and reverse CSR graphs instead, exploring two small balls
rather than one large one. Heap entries are packed into single integers
(distance << shift | node), which removes tuple allocation/comparison from
the hot loop. Parsing is one C-level split + map(int, ...).
"""

import heapq
import os
import sys

INF = 1 << 62


def build_csr(n, us, vs, ws):
    deg = [0] * n
    for u in us:
        deg[u] += 1
    off = [0] * (n + 1)
    s = 0
    for u in range(n):
        off[u] = s
        s += deg[u]
    off[n] = s
    m = len(us)
    to = [0] * m
    w = [0] * m
    cur = off[:]
    for u, v, wt in zip(us, vs, ws):
        p = cur[u]
        to[p] = v
        w[p] = wt
        cur[u] = p + 1
    return off, to, w


def bidir(s, t, foff, fto, fw, roff, rto, rw, df, db, shift, mask):
    """Exact s-t distance by bidirectional Dijkstra (-1 if unreachable).

    df/db are INF-filled scratch arrays; returns (distance, touched_f,
    touched_b) so the caller can reset the scratch arrays afterwards.
    """
    push = heapq.heappush
    pop = heapq.heappop
    df[s] = 0
    db[t] = 0
    tf = [s]
    tb = [t]
    pqf = [s]
    pqb = [t]
    mu = INF
    while pqf and pqb:
        topf = pqf[0] >> shift
        topb = pqb[0] >> shift
        if topf + topb >= mu:
            break
        if topf <= topb:
            key = pop(pqf)
            u = key & mask
            d = key >> shift
            if d != df[u]:
                continue
            du = db[u]
            if du != INF and d + du < mu:
                mu = d + du
            for p in range(foff[u], foff[u + 1]):
                v = fto[p]
                nd = d + fw[p]
                if nd < df[v]:
                    if df[v] == INF:
                        tf.append(v)
                    df[v] = nd
                    push(pqf, (nd << shift) + v)
                dv = db[v]
                if dv != INF and nd + dv < mu:
                    mu = nd + dv
        else:
            key = pop(pqb)
            u = key & mask
            d = key >> shift
            if d != db[u]:
                continue
            du = df[u]
            if du != INF and d + du < mu:
                mu = d + du
            for p in range(roff[u], roff[u + 1]):
                v = rto[p]
                nd = d + rw[p]
                if nd < db[v]:
                    if db[v] == INF:
                        tb.append(v)
                    db[v] = nd
                    push(pqb, (nd << shift) + v)
                dv = df[v]
                if dv != INF and nd + dv < mu:
                    mu = nd + dv
    return (mu if mu != INF else -1), tf, tb


def solve(data):
    nums = list(map(int, data.split()))
    if len(nums) < 3:
        return ""
    n, m, q = nums[0], nums[1], nums[2]
    if q <= 0:
        return ""
    e = nums[3:3 + 3 * m]
    qs = nums[3 + 3 * m:3 + 3 * m + 2 * q]
    us = e[0::3]
    vs = e[1::3]
    ws = e[2::3]
    ss = qs[0::2]
    ts = qs[1::2]
    # Trust N, but never index out of range if an id strays past it.
    if us:
        n = max(n, max(us) + 1, max(vs) + 1)
    if ss:
        n = max(n, max(ss) + 1, max(ts) + 1)

    # CSR forward adjacency by counting sort.
    off, to, w = build_csr(n, us, vs, ws)

    ans = [0] * q
    groups = {}
    for idx, (src, tgt) in enumerate(zip(ss, ts)):
        if src == tgt:
            ans[idx] = 0
        else:
            lst = groups.get(src)
            if lst is None:
                groups[src] = [(tgt, idx)]
            else:
                lst.append((tgt, idx))

    dist = [INF] * n
    dist_b = [INF] * n
    flag = bytearray(n)
    shift = max(1, n.bit_length())
    mask = (1 << shift) - 1
    push = heapq.heappush
    pop = heapq.heappop

    # Bidirectional search wins on branching graphs (balls grow
    # exponentially in radius) but loses to plain Dijkstra on corridor-like
    # graphs (balls grow linearly, so the meeting checks are pure overhead).
    # Average out-degree separates the two well enough: build the reverse
    # CSR only when single-target sources exist and the graph branches.
    single = [src for src, lst in groups.items()
              if len({t for t, _ in lst}) == 1]
    rev = build_csr(n, vs, us, ws) if single and m * 5 >= n * 11 else None

    for src, lst in groups.items():
        targets = {t for t, _ in lst}
        if rev is not None and len(targets) == 1:
            tgt = next(iter(targets))
            d, tf, tb = bidir(src, tgt, off, to, w,
                              rev[0], rev[1], rev[2],
                              dist, dist_b, shift, mask)
            for _, idx in lst:
                ans[idx] = d
            for v in tf:
                dist[v] = INF
            for v in tb:
                dist_b[v] = INF
            continue
        for t in targets:
            flag[t] = 1
        rem = len(targets)
        dist[src] = 0
        touched = [src]
        pq = [src]
        while pq:
            key = pop(pq)
            u = key & mask
            d = key >> shift
            if d != dist[u]:
                continue
            if flag[u]:
                flag[u] = 0
                rem -= 1
                if rem == 0:
                    break
            for p in range(off[u], off[u + 1]):
                v = to[p]
                nd = d + w[p]
                if nd < dist[v]:
                    if dist[v] == INF:
                        touched.append(v)
                    dist[v] = nd
                    push(pq, (nd << shift) + v)
        for t, idx in lst:
            flag[t] = 0
            d = dist[t]
            ans[idx] = d if d != INF else -1
        for v in touched:
            dist[v] = INF

    return "\n".join(map(str, ans)) + "\n"


def main():
    in_dir = "/input"
    if os.path.isdir(in_dir):
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
        if names:
            os.makedirs("/output", exist_ok=True)
            for name in names:
                with open(os.path.join(in_dir, name), "rb") as fh:
                    out = solve(fh.read())
                with open(os.path.join("/output", name[:-3] + ".out"), "w") as fh:
                    fh.write(out)
            return
    sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
