import pandas as pd, json, sys, itertools, collections, random
sys.path.insert(0, 'code')
from tiecore import MEASURES, ORDER
def traj(row):
    sp = json.loads(row.score_progression); ms = row.max_score
    ss = []; best = 0.0
    for e in sp:
        v = max(0.0, e['score'] / ms) if ms else 0.0
        if v > best: best = v; ss.append((int(e['step']), v))
    import os
    if os.environ.get('PRFINAL'): best = max(0.0, row.score / ms) if ms else 0.0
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
def rates(groups, game_list):
    """groups: {game: {model: [traj,...]}} ; one trajectory per (model, game) already selected => list of length 1"""
    per = {}
    for g in game_list:
        ms = groups[g]; models = sorted(ms)
        ties = collections.Counter(); n = 0
        for a, b in itertools.combinations(models, 2):
            for ta in ms[a]:
                for tb in ms[b]:
                    n += 1
                    for k, f in MEASURES.items(): ties[k] += f(ta, tb) == 0
        per[g] = {k: 100 * ties[k] / n for k in ORDER}
    return {k: sum(per[g][k] for g in per) / len(per) for k in ORDER}
mode = sys.argv[1]; MINFRAC = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
out = {}
for bench in ['jericho', 'scienceworld']:
    df = pd.read_parquet(f'data/tales/{bench}.parquet', columns=['transcript_id', 'game', 'model', 'score', 'max_score', 'score_progression'])
    keep = df.groupby('model').game.nunique(); df = df[df.model.isin(keep[keep >= MINFRAC * df.game.nunique()].index)].sort_values('transcript_id')
    G = collections.defaultdict(lambda: collections.defaultdict(list))
    for row in df.itertuples(): G[row.game][row.model].append(traj(row))
    rng = random.Random(0)
    for g in G:
        for m in G[g]:
            L = G[g][m]
            if mode == 'first': G[g][m] = L[:1]
            elif mode == 'random': G[g][m] = [rng.choice(L)]
            elif mode == 'last': G[g][m] = L[-1:]
            elif mode == 'best': G[g][m] = [max(L, key=lambda t: (t['pr'], -(t['ss'][-1][0] if t['ss'] else 0)))]
            elif mode == 'worst': G[g][m] = [min(L, key=lambda t: t['pr'])]
            elif mode == 'seed1': G[g][m] = L[:1]
            elif mode == 'mean': G[g][m] = [mean_traj(L)]
    out[bench] = rates(G, sorted(G))
    print(bench, df.model.nunique(), len(G), {k: round(v, 2) for k, v in out[bench].items()}, flush=True)
print(mode, 'TALES mean', {k: round((out['jericho'][k] + out['scienceworld'][k]) / 2, 2) for k in ORDER})
print('paper      SR 84.05 PR 27.61 SPL 80.73 LR 22.66 RPP 23.04 IPP 23.18')
