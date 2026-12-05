"""Shared tie-rate core for 2606.17541 Table 8 (definitions of Section 3).
A trajectory is a dict: sr (0/1), pr (final/max return in [0,1]), ss = [(t, cumulative_return), ...] with t >= 1 increasing.
Settings identical to the AgentBoard script that reproduced the paper exactly: exact float equality by default,
levels = raw float union of achieved returns + {0, 1}, IPP uses raw increments with inf - inf -> nan -> 0."""
import math, itertools
INF = math.inf
def g_of(ss):
    def g(R):
        if R <= 0: return 0
        for t, r in ss:
            if r >= R: return t
        return INF
    return g
def sgn(x): return 0 if x != x else (x > 0) - (x < 0)
def levels(a, b): return sorted({0.0, 1.0} | {r for _, r in a} | {r for _, r in b})
def d_lr(a, b):
    ga, gb = g_of(a), g_of(b)
    for R in reversed(levels(a, b)):
        if ga(R) != gb(R): return sgn(gb(R) - ga(R))
    return 0
def d_rpp(a, b):
    ga, gb, L = g_of(a), g_of(b), levels(a, b)
    return sum((L[k] - L[k-1]) * sgn(gb(L[k]) - ga(L[k])) for k in range(1, len(L)))
def d_ipp(a, b):
    ga, gb, L = g_of(a), g_of(b), levels(a, b)
    return sum((L[k] - L[k-1]) * sgn((gb(L[k]) - gb(L[k-1])) - (ga(L[k]) - ga(L[k-1]))) for k in range(1, len(L)))
def spl(x):
    g1 = g_of(x['ss'])(1.0); return 0.0 if g1 == INF else 1.0 / g1
MEASURES = {
    'SR': lambda a, b: a['sr'] - b['sr'],
    'PR': lambda a, b: a['pr'] - b['pr'],
    'SPL': lambda a, b: spl(a) - spl(b),
    'LR': lambda a, b: d_lr(a['ss'], b['ss']),
    'RPP': lambda a, b: d_rpp(a['ss'], b['ss']),
    'IPP': lambda a, b: d_ipp(a['ss'], b['ss']),
}
ORDER = list(MEASURES)
def task_tie_rates(D, tol=0.0):
    """D: {model: {instance: traj}}. Units = instances present for all models x unordered model pairs."""
    models = sorted(D)
    inst = sorted(set.intersection(*[set(v) for v in D.values()]))
    pairs = list(itertools.combinations(models, 2))
    ties = {k: 0 for k in MEASURES}
    for i in inst:
        for m1, m2 in pairs:
            a, b = D[m1][i], D[m2][i]
            for k, f in MEASURES.items():
                ties[k] += abs(f(a, b)) <= tol
    n = len(inst) * len(pairs)
    return {k: 100 * v / n for k, v in ties.items()} | {'models': len(models), 'instances': len(inst), 'comparisons': n}
def bench_mean(per_task):
    ts = list(per_task); return {k: sum(per_task[t][k] for t in ts) / len(ts) for k in MEASURES}
def traj_from_final(ret, steps, success=None):
    """Only a terminal return: f jumps from 0 to ret at the last step (no intermediate rewards)."""
    steps = max(int(steps), 1)
    sr = float(ret >= 1.0) if success is None else float(success)
    return dict(sr=sr, pr=float(ret), ss=[(steps, float(ret))] if ret > 0 else [])
