"""Tie-rate metrics from arXiv 2606.17541, Section 3 and Appendix E.1.

A trajectory is a nondecreasing return f(t) in [0, 1], stored as a list of
(time, return) jumps with strictly increasing returns. g(R) is the first time
the return is at least R, or infinity if that return is never reached. g(R) = 0
for R <= 0 (nothing has been required yet).

SPL ties compare g(1), not the reciprocal: a logged step of 0 occurs in
AgentBoard, and 1/g(1) is then undefined, but equality of g(1) is well-defined.
The paper's SPL is mu = g(1)^{-1} for a success and 0 otherwise (k = 1).
"""

from __future__ import annotations

INF = float("inf")

METRICS = ("SR", "PR", "SPL", "LR", "RPP", "IPP")


def sign_diff(later: float, earlier: float) -> int:
    """sign(later - earlier), with inf - inf = 0 as in the RPP formula."""
    if later == earlier:
        return 0
    if later == INF:
        return 1
    if earlier == INF:
        return -1
    return 1 if later > earlier else -1


def g_at(jumps: tuple, level: float, reach_tol: float = 0.0) -> float:
    """First time return reaches `level`.

    reach_tol > 0 treats a return within reach_tol below `level` as having
    reached it. The headline audit uses 0: AgentBoard logs contain returns
    that differ by a few ulps (0.5 versus 0.49999999999999994) and the printed
    PR cell counts those as different.
    """
    if level <= 0:
        return 0
    for t, r in jumps:
        if r + reach_tol >= level:
            return t
    return INF


def terminal_return(jumps: tuple) -> float:
    return jumps[-1][1] if jumps else 0.0


def _levels(j1: tuple, j2: tuple) -> list[float]:
    levels = {0.0, 1.0}
    for _, r in j1:
        levels.add(min(float(r), 1.0))
    for _, r in j2:
        levels.add(min(float(r), 1.0))
    return sorted(levels)


def preference_deltas(j1: tuple, j2: tuple, ipp_mode: str = "both_started", reach_tol: float = 0.0) -> dict:
    """Return LR, RPP, and IPP preferences in [-1, 1].

    ipp_mode:
      both_started — a segment [R_{k-1}, R_k) is scored only when both
        trajectories have reached R_{k-1}. An unfinished interval that was
        started has increment infinity. This is the reading under which
        AgentBoard IPP rounds to the printed 36.11, and under which IPP
        equals RPP on a single terminal jump (no intermediate rewards).
      endpoint_inf — every segment is scored; the increment is infinity
        whenever the segment's end level was not reached, including when the
        start level was never reached either.
    """
    levels = _levels(j1, j2)
    lr = 0
    for level in reversed(levels):
        g1, g2 = g_at(j1, level, reach_tol), g_at(j2, level, reach_tol)
        if g1 != g2:
            lr = sign_diff(g2, g1)
            break
    rpp = 0.0
    ipp = 0.0
    for left, right in zip(levels, levels[1:]):
        if right <= left:
            continue
        g1, g2 = g_at(j1, right, reach_tol), g_at(j2, right, reach_tol)
        width = right - left
        rpp += width * sign_diff(g2, g1)
        start1, start2 = g_at(j1, left, reach_tol), g_at(j2, left, reach_tol)
        if ipp_mode == "both_started" and (start1 == INF or start2 == INF):
            continue
        d1 = INF if g1 == INF else g1 - start1
        d2 = INF if g2 == INF else g2 - start2
        ipp += width * sign_diff(d2, d1)
    return {"LR": lr, "RPP": rpp, "IPP": ipp}


def pair_ties(j1: tuple, j2: tuple, pr_tol: float = 0.0, pref_tol: float = 0.0,
              ipp_mode: str = "both_started", reach_tol: float = 0.0) -> dict:
    g1, g2 = g_at(j1, 1.0, reach_tol), g_at(j2, 1.0, reach_tol)
    p1, p2 = terminal_return(j1), terminal_return(j2)
    deltas = preference_deltas(j1, j2, ipp_mode=ipp_mode, reach_tol=reach_tol)
    return {
        "SR": (g1 < INF) == (g2 < INF),
        "PR": abs(p1 - p2) <= pr_tol,
        "SPL": g1 == g2,
        "LR": deltas["LR"] == 0,
        "RPP": abs(deltas["RPP"]) <= pref_tol,
        "IPP": abs(deltas["IPP"]) <= pref_tol,
        "deltas": deltas,
    }


def tie_rates(trajs_by_system: dict, pr_tol: float = 0.0, pref_tol: float = 0.0,
              ipp_mode: str = "both_started", reach_tol: float = 0.0) -> dict:
    """Percent of unordered system pairs, on each instance both systems have, with a zero preference.

    Instances are aligned by index into each system's trajectory list. A missing
    entry (None) drops that system from that instance only.
    """
    systems = list(trajs_by_system)
    n_inst = len(next(iter(trajs_by_system.values())))
    counts = {m: 0 for m in METRICS}
    n = 0
    for i in range(n_inst):
        present = []
        for name in systems:
            jumps = trajs_by_system[name][i]
            if jumps is not None:
                present.append(jumps)
        for a in range(len(present)):
            for b in range(a + 1, len(present)):
                ties = pair_ties(present[a], present[b], pr_tol=pr_tol, pref_tol=pref_tol,
                                 ipp_mode=ipp_mode, reach_tol=reach_tol)
                n += 1
                for m in METRICS:
                    counts[m] += int(ties[m])
    if n == 0:
        return {m: None for m in METRICS} | {"comparisons": 0}
    return {m: 100.0 * counts[m] / n for m in METRICS} | {"comparisons": n}


def macro(task_rates: list[dict]) -> dict:
    out = {}
    for m in METRICS:
        vals = [r[m] for r in task_rates]
        out[m] = sum(vals) / len(vals)
    out["comparisons"] = sum(r["comparisons"] for r in task_rates)
    return out
