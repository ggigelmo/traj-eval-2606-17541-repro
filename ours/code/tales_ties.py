"""TALES tie rates (PEARLS-Lab/TALES-Trajectories at commit ad42bcc, 2026-04-08; latest before 11 April 2026).
Tasks: jericho (55 games) and scienceworld (30 tasks), each >= 30 instances. Model = the 'model' column; models present on
fewer than half of a task's games are dropped (jericho 54 models, scienceworld 53, as in Table 4).
f_s(t) = running max of max(0, score/max_score) from score_progression for each transcript s; the (model, game) trajectory is the
mean over all its transcripts (seeds/agent variants): f(t) = mean_s f_s(t). SR = all transcripts succeed (score >= max_score),
PR = mean_s max f_s. Comparisons: every unordered pair of models that both have the game.
Sensitivity variants: single transcript (first by id / random / best / worst) per (model, game)."""
import pandas as pd, json, sys, os, itertools, collections, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiecore import MEASURES, ORDER
def traj(row):
    sp = json.loads(row.score_progression); ms = row.max_score; ss = []; best = 0.0
    for e in sp:
        v = max(0.0, e['score'] / ms) if ms else 0.0
        if v > best: best = v; ss.append((int(e['step']), v))
    return dict(sr=float(row.score >= ms), pr=best, ss=ss)
def mean_traj(L):
    ts = sorted({t for x in L for t, _ in x['ss']})
    def val(x, t):
        v = 0.0
        for tt, r in x['ss']:
            if tt <= t: v = r
        return v
    ss = []; prev = 0.0
    for t in ts:
        v = sum(val(x, t) for x in L) / len(L)
        if v > prev: ss.append((t, v)); prev = v
    return dict(sr=float(all(x['sr'] for x in L)), pr=sum(x['pr'] for x in L) / len(L), ss=ss)
def task_rates(G, tol):
    per = {}
    for g in sorted(G):
        ms = sorted(G[g]); ties = collections.Counter(); n = 0
        for a, b in itertools.combinations(ms, 2):
            n += 1
            for k, f in MEASURES.items(): ties[k] += abs(f(G[g][a], G[g][b])) <= tol
        per[g] = {k: 100 * ties[k] / n for k in ORDER}
    return {k: sum(per[g][k] for g in per) / len(per) for k in ORDER}
def main(root, outp):
    out = {}
    raw = {}
    for task in ('jericho', 'scienceworld'):
        df = pd.read_parquet(f'{root}/{task}.parquet', columns=['transcript_id', 'game', 'model', 'score', 'max_score', 'score_progression'])
        keep = df.groupby('model').game.nunique(); df = df[df.model.isin(keep[keep >= 0.5 * df.game.nunique()].index)].sort_values('transcript_id')
        G = collections.defaultdict(lambda: collections.defaultdict(list))
        for row in df.itertuples(): G[row.game][row.model].append(traj(row))
        raw[task] = (G, df.model.nunique(), len(G))
    rng = random.Random(0)
    sel = {'mean_over_transcripts': mean_traj, 'first_transcript': lambda L: L[0], 'random_transcript': lambda L: rng.choice(L),
           'best_transcript': lambda L: max(L, key=lambda t: t['pr']), 'worst_transcript': lambda L: min(L, key=lambda t: t['pr'])}
    for name, fn in sel.items():
        for tol in ((0.0, 1e-9) if name == 'mean_over_transcripts' else (0.0,)):
            per = {}
            for task, (G, nm, ng) in raw.items():
                H = {g: {m: fn(L) for m, L in G[g].items()} for g in G}
                per[task] = task_rates(H, tol) | {'models': nm, 'instances': ng}
            mean = {k: (per['jericho'][k] + per['scienceworld'][k]) / 2 for k in ORDER}
            key = f'{name}|tol={tol}'; out[key] = {'per_task': per, 'mean': mean}
            print(key, {k: round(v, 2) for k, v in mean.items()}, {t: (per[t]['models'], per[t]['instances']) for t in per}, flush=True)
    print('paper TALES: SR 84.05 PR 27.61 SPL 80.73 LR 22.66 RPP 23.04 IPP 23.18')
    json.dump(out, open(outp, 'w'), indent=1)
main(sys.argv[1], sys.argv[2])
