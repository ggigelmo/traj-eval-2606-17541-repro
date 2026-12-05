"""TheAgentCompany tie rates. Pinned commit 47f378a (last before 2026-04-12). 16 systems with all 175 task results
(MUSE 174 and the two claude37 partial runs, 41 each, are excluded). Task names are normalised by dropping '-image'.
Return = TAC partial-completion score (0.5*result/total + 0.5*full_completion) reached at the last step; success = full completion.
Steps = agent actions in the trajectory (OpenHands events with an 'action' key from source 'agent'; OWL rounds; MUSE assistant turns).
Sensitivity: return = result/total (checkpoint fraction)."""
import json, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiecore import task_tie_rates, traj_from_final, ORDER
R = json.load(open(sys.argv[1])); out = {}
cnt = collections.Counter(r['system'] for r in R); full = {s for s, n in cnt.items() if n == 175}
for ret in ('official', 'fraction'):
    for tol in (0.0, 1e-9):
        D = collections.defaultdict(dict)
        for r in R:
            if r['system'] not in full: continue
            x = r['final_result'] / r['final_total']; fu = r['final_result'] == r['final_total']
            if ret == 'official': x = 0.5 * x + 0.5 * fu
            D[r['system']][r['task'].replace('-image', '')] = traj_from_final(x, r['n_actions'] or 0, fu)
        res = task_tie_rates(D, tol); key = f'return={ret}|tol={tol}'
        out[key] = {'per_task': {'tac': res}, 'mean': {k: res[k] for k in ORDER}, 'systems': sorted(full)}
        print(key, {k: round(res[k], 2) for k in ORDER}, res['models'], res['instances'], flush=True)
print('paper TAC: SR 80.88 PR 49.78 SPL 76.01 LR 32.3 RPP 34.75 IPP 34.75')
json.dump(out, open(sys.argv[2], 'w'), indent=1)
