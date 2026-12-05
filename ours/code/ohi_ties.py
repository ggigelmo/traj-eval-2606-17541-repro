"""OpenHands-Index (pinned d0aa8b5, results/ only, commit0 excluded) tie rates.
Trajectory: binary success (report.json resolved_ids) reached at step L = number of agent ActionEvents; failure never reaches 1.
Variants: model set (pin vs paper-count-matched) x missing-instance handling (fail vs pair-available)."""
import json, glob, sys, os, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiecore import MEASURES, ORDER, traj_from_final
BENCH = ['gaia', 'swe-bench', 'swe-bench-multimodal', 'swt-bench']
PAPER_DROP = {'swe-bench': {'Trinity-Large-Thinking'}, 'swt-bench': {'MiniMax-M2.7', 'Nemotron-3-Nano'}}
def load(root):
    D = collections.defaultdict(dict)
    for f in sorted(glob.glob(f'{root}/*.json')):
        x = json.load(open(f)); b, m = x['benchmark'], x['model']
        rep = [v for v in x['reports'].values() if isinstance(v, dict) and 'resolved_ids' in v]
        if not rep: D[b][m] = None; continue
        res = set(rep[0]['resolved_ids']); recs = {}
        for k in x['files']:
            if k.endswith('/output.jsonl'):
                for r in x['files'][k]:
                    if r['instance_id'] not in recs or (r['attempt'] or 0) >= (recs[r['instance_id']]['attempt'] or 0): recs[r['instance_id']] = r
        D[b][m] = {i: traj_from_final(1.0 if i in res else 0.0, r['kinds'].get('agent:ActionEvent', 0)) for i, r in recs.items()}
        D[b][m + '#len'] = {i: r['kinds'].get('agent:ActionEvent', 0) for i, r in recs.items()}
    return D
def rates(D, models_drop=None, missing='fail', tol=0.0):
    per = {}
    for b in BENCH:
        ms = sorted(m for m in D[b] if not m.endswith('#len') and D[b][m] is not None and m not in (models_drop or {}).get(b, set()))
        inst = sorted(set().union(*[set(D[b][m]) for m in ms]))
        FAIL = traj_from_final(0.0, 1)
        ties = collections.Counter(); n = 0
        for i in inst:
            for a, c in itertools.combinations(ms, 2):
                ta, tc = D[b][a].get(i), D[b][c].get(i)
                if missing == 'pair' and (ta is None or tc is None): continue
                ta, tc = ta or FAIL, tc or FAIL; n += 1
                for k, f in MEASURES.items(): ties[k] += abs(f(ta, tc)) <= tol
        lens = [D[b][m + '#len'][i] for m in ms for i in D[b][m]]
        per[b] = {k: 100 * ties[k] / n for k in ORDER} | {'models': len(ms), 'instances': len(inst), 'comparisons': n, 'avg_len': sum(lens) / len(lens)}
    return per, {k: sum(per[b][k] for b in BENCH) / len(BENCH) for k in ORDER}
if __name__ == '__main__':
    D = load(sys.argv[1]); out = {}
    for mset, drop in [('paper_counts', PAPER_DROP), ('pin_all', None)]:
        for miss in ('fail', 'pair'):
            for tol in (0.0, 1e-9):
                per, mean = rates(D, drop, miss, tol); key = f'{mset}|missing={miss}|tol={tol}'; out[key] = {'per_task': per, 'mean': mean}
                print(key, {k: round(v, 2) for k, v in mean.items()}, {b: (per[b]['models'], per[b]['instances'], round(per[b]['avg_len'], 2)) for b in BENCH}, flush=True)
    print('paper OHI: SR 74.56 PR 74.56 SPL 36.77 LR 36.77 RPP 36.77 IPP 36.77; Table4 len gaia 19.87 swe 67.04 mm 87.94 swt 47.74')
    json.dump(out, open(sys.argv[2], 'w'), indent=1)
