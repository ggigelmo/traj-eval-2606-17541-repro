"""SGRL (REBUILT, NOT EXACT) tie rates from the rollouts produced by code/sgrl/train.py on Modal.
Systems per domain = oracle + random + every saved learner checkpoint. Units = instance x unordered system pair; mean over the 3 domains."""
import json, glob, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiecore import task_tie_rates, ORDER
root, outp = sys.argv[1], sys.argv[2]
out = {}
for tol in (0.0, 1e-9):
    per = {}; ladders = {}
    for d in ('doorkey', 'fourrooms', 'taxi'):
        D = {}; lad = []
        for f in sorted(glob.glob(f'{root}/{d}__*.json')):
            if f.endswith('__instances.json'): continue
            x = json.load(open(f))
            D[x['system']] = {i: {'sr': t['sr'], 'pr': t['pr'], 'ss': [tuple(s) for s in t['ss']]} for i, t in enumerate(x['trajs'])}
            lad.append((x['system'], round(x['SR'], 3), round(x['PR'], 3)))
        per[d] = task_tie_rates(D, tol); ladders[d] = sorted(lad, key=lambda z: (z[2], z[1]))
    mean = {k: sum(per[d][k] for d in per) / 3 for k in ORDER}
    out[f'tol={tol}'] = {'per_task': per, 'mean': mean, 'ladders': ladders}
    print(f'tol={tol}', {k: round(v, 2) for k, v in mean.items()}, {d: (per[d]['models'], per[d]['instances']) for d in per})
    for d in per: print('  ', d, {k: round(per[d][k], 2) for k in ORDER})
print('paper SGRL: SR 56.1 PR 53.08 SPL 47.74 LR 44.49 RPP 44.63 IPP 44.66 ; models doorkey 30 fourrooms 26 taxi 18')
json.dump(out, open(outp, 'w'), indent=1)
