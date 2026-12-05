"""2606.17541 Table 8, AgentBoard column: instance-level tie rates for SR, PR, SPL, LR, RPP, IPP.
Usage: python table8_agentboard.py data/baseline_results [--with-deepseek] [--tol 1e-12]
Settings that reproduce the paper exactly: 12 models (deepseek-67b excluded), exact float equality (Delta == 0),
levels = raw float union of achieved returns + {0, 1}, time t = step+1, IPP with inf-inf -> 0."""
import re, ast, itertools, math, os, sys, json, argparse
INF = math.inf
TASKS = ['alfworld', 'babyai', 'pddl', 'scienceworld', 'tool-query', 'webshop']
PAPER = {'SR': 78.88, 'PR': 43.49, 'SPL': 75.87, 'LR': 33.27, 'RPP': 34.93, 'IPP': 36.11}
LINE = re.compile(r'^\[EXP\] (\d+): \[success_rate\]: (\S+), \[progress_rate\]: (\S+), \[grounding_acc\]: (\S+), \[score_state\]: (\[.*\])\s*$')

def load(root, model, task):
    out = {}
    for ln in open(os.path.join(root, model, task + '.txt')):
        m = LINE.match(ln)
        if m:
            i, sr, pr, _, ss = m.groups()
            sr = {'True': '1', 'False': '0'}.get(sr, sr).rstrip(',')
            out[int(i)] = dict(sr=float(sr), pr=float(pr.rstrip(',')), ss=[(int(s) + 1, float(r)) for s, r in ast.literal_eval(ss)])
    return out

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

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('root'); ap.add_argument('--with-deepseek', action='store_true'); ap.add_argument('--tol', type=float, default=0.0)
    a = ap.parse_args()
    models = sorted(d for d in os.listdir(a.root) if os.path.isdir(os.path.join(a.root, d)) and not d.startswith('.'))
    if not a.with_deepseek: models = [m for m in models if m != 'deepseek-67b']
    per_task = {}
    for task in TASKS:
        D = {m: load(a.root, m, task) for m in models}
        inst = sorted(set.intersection(*[set(v) for v in D.values()]))
        pairs = list(itertools.combinations(models, 2))
        ties = {k: 0 for k in MEASURES}
        for i in inst:
            for m1, m2 in pairs:
                for k, f in MEASURES.items():
                    ties[k] += abs(f(D[m1][i], D[m2][i])) <= a.tol
        n = len(inst) * len(pairs)
        per_task[task] = {k: 100 * v / n for k, v in ties.items()} | {'instances': len(inst), 'comparisons': n}
    mean = {k: sum(per_task[t][k] for t in TASKS) / len(TASKS) for k in MEASURES}
    print(f'models={len(models)} tol={a.tol}')
    print(f"{'measure':6s} {'ours':>7s} {'paper':>7s} {'diff':>6s}")
    for k in MEASURES: print(f'{k:6s} {mean[k]:7.2f} {PAPER[k]:7.2f} {mean[k]-PAPER[k]:+6.2f}')
    json.dump({'models': models, 'tol': a.tol, 'per_task': per_task, 'mean': mean}, open(f"table8_ab_{len(models)}m_tol{a.tol}.json", 'w'), indent=1)
main()
