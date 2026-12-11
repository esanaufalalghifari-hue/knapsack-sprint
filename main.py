"""0/1 Knapsack Blitz — exact solver (Python 3.13, stdlib only).

Reads the batch from $MAKEFUN_INPUT_DIR/<id>.in (default /input) and writes
one answer per case to $MAKEFUN_OUTPUT_DIR/<id>.out (default /output).

Per case it picks the cheapest exact method the case's bounds allow:
  * every usable item fits          -> sum of values
  * n <= 30 (or otherwise cheapest) -> meet in the middle
  * n * W small                      -> DP over capacities (SWAR bigints)
  * n * total value small            -> DP over values (SWAR bigints)
  * otherwise                       -> Pareto-frontier fallback (exact)

The DPs run as SWAR (SIMD Within A Register): the whole DP row is packed
into one Python int, 64 bits per lane, and each item updates every lane at
once with a handful of C-level bigint ops. Lane values stay below 2**45
(the largest possible total value is about 2e13), bit 63 of each lane is
the guard bit for the lane-wise compare.
"""

import os
from bisect import bisect_right
from operator import itemgetter

INF = 1 << 62
LANE = 64
GUARD = 63
LANE_MASK = (1 << LANE) - 1


def _repunit(nlanes):
    # 1 in every lane: sum_k 2**(64k)
    return ((1 << (LANE * nlanes)) - 1) // LANE_MASK


def dp_capacity(items, W):
    """Max value, capacity W. Lane i holds the best value, weight <= i."""
    nlanes = W + 1
    R = _repunit(nlanes)
    G = R << GUARD
    ALL = (1 << (LANE * nlanes)) - 1
    dp = 0
    for wt, val in items:
        # candidate: this item on top of any subset of weight <= j - wt
        t = (dp + val * R) << (wt * LANE)
        t &= ALL
        # lane-wise max(dp, t): the guard bit of (dp|G) - t is 1 iff dp >= t
        c = (dp | G) - t
        g = c & G
        M = g - (g >> GUARD)
        dp = t ^ ((dp ^ t) & M)
    return dp >> (W * LANE)


def dp_value(items, V, W):
    """Min weight to reach each value; answer is the largest v with dp[v] <= W."""
    nlanes = V + 1
    R = _repunit(nlanes)
    G = R << GUARD
    ALL = (1 << (LANE * nlanes)) - 1
    # lane 0 = 0, other lanes = INF (unreachable)
    dp = (INF * R) & ~LANE_MASK
    INF_R = INF * R
    for wt, val in items:
        t = (dp + wt * R) << (val * LANE)
        t &= ALL
        # lanes below val are not candidates: fill them with INF, not 0
        t |= INF_R & ((1 << (val * LANE)) - 1)
        # lane-wise min(dp, t): the guard bit of (t|G) - dp is 1 iff t >= dp
        c = (t | G) - dp
        g = c & G
        M = g - (g >> GUARD)
        dp = t ^ ((dp ^ t) & M)
    # lanes are not monotone in v, so scan them all (C-level to_bytes + loop)
    b = dp.to_bytes(8 * nlanes, "little")
    best = 0
    for v in range(nlanes):
        if int.from_bytes(b[v * 8:(v + 1) * 8], "little") <= W and v > best:
            best = v
    return best


def meet_in_middle(items, W):
    """Exact meet in the middle, n <= ~34.

    Subsets are packed into single ints, key = (weight << 40) | value:
    a subset's value is below 2**40 (at most 30 items of at most 1e9), so
    sorting the ints sorts by (weight, value) and no tuples are built.
    """
    VBITS = 40
    VMASK = (1 << VBITS) - 1
    n = len(items)
    half = n // 2
    left = items[:half]
    right = items[half:]

    subs = [0]
    for wt, val in left:
        add = (wt << VBITS) + val
        subs += [k + add for k in subs if (k >> VBITS) + wt <= W]
    subs.sort()
    pw = []
    pv = []
    best = -1
    for k in subs:
        v = k & VMASK
        if v > best:
            pw.append(k >> VBITS)
            pv.append(v)
            best = v

    ans = pv[-1] if pv else 0
    subs_r = [0]
    for wt, val in right:
        add = (wt << VBITS) + val
        subs_r += [k + add for k in subs_r if (k >> VBITS) + wt <= W]
    for k in subs_r:
        i = bisect_right(pw, W - (k >> VBITS)) - 1
        if i >= 0:
            tot = (k & VMASK) + pv[i]
            if tot > ans:
                ans = tot
    return ans


def frontier(items, W):
    """Pareto frontier of (weight, value) pairs, built item by item. Exact."""
    front = [(0, 0)]
    for wt, val in items:
        shifted = [(w + wt, v + val) for w, v in front if w + wt <= W]
        merged = sorted(front + shifted)
        new = []
        best = -1
        for w, v in merged:
            if v > best:
                new.append((w, v))
                best = v
        front = new
    return front[-1][1] if front else 0


def solve_case(items, W):
    # Drop items that can never help: too heavy, or worth nothing.
    usable = [(w, v) for w, v in items if w <= W and v > 0]
    n = len(usable)
    if n == 0:
        return 0
    total_w = sum(map(itemgetter(0), usable))
    total_v = sum(map(itemgetter(1), usable))
    if total_w <= W:
        return total_v

    # Cheapest exact method under the bounds this case meets.
    cap_cost = n * W if W <= 2000000 else None
    val_cost = n * total_v if total_v <= 2000000 else None
    if n <= 30:
        # Meet in the middle costs ~2**(n/2); a tiny capacity DP can be cheaper.
        mitm_cost = (1 << (n // 2 + 1)) * 4
        if cap_cost is not None and cap_cost <= mitm_cost:
            return dp_capacity(usable, W)
        return meet_in_middle(usable, W)
    if cap_cost is not None and (val_cost is None or cap_cost <= val_cost):
        return dp_capacity(usable, W)
    if val_cost is not None:
        return dp_value(usable, total_v, W)
    # No DP bound met and n > 30: the bounds say every item fits, but the
    # total-weight check above already covered that; fall back to frontier.
    return frontier(usable, W)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = os.listdir(in_dir)
    in_name = None
    for nm in names:
        if nm.endswith(".in"):
            in_name = nm
            break
    if in_name is None:
        in_name = names[0]
    with open(os.path.join(in_dir, in_name), "rb") as f:
        raw = f.read()
    nums = list(map(int, raw.split()))
    t = nums[0]
    pos = 1
    out_lines = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        ws = nums[pos:pos + 2 * n:2]
        vs = nums[pos + 1:pos + 2 * n:2]
        pos += 2 * n
        out_lines.append(str(solve_case(list(zip(ws, vs)), W)))
    out_name = in_name[:-3] + ".out" if in_name.endswith(".in") else in_name + ".out"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, out_name), "w") as f:
        f.write("\n".join(out_lines))
        f.write("\n")


if __name__ == "__main__":
    main()
