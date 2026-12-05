"""Spawn calls on the DEPLOYED app (no live client needed). Usage: python spawn_deployed.py <what> <calls_json>
what: ab | ref | train | smoke"""
import sys, json, modal
APP = 'traj-eval-repro'
what, out = sys.argv[1], sys.argv[2]
calls = []
if what == 'ab':
    c = modal.Function.from_name(APP, 'ab_token').spawn(); calls.append({'fn': 'ab_token', 'call_id': c.object_id})
if what == 'ref':
    f = modal.Function.from_name(APP, 'reference')
    for d in ('taxi', 'doorkey', 'fourrooms'):
        c = f.spawn(d); calls.append({'fn': 'reference', 'domain': d, 'call_id': c.object_id})
if what in ('train', 'smoke'):
    f = modal.Function.from_name(APP, 'train_one')
    runs = [('taxi', a, s) for a in ('ppo', 'dqn', 'qrdqn') for s in (0, 1, 2)] + \
           [(d, a, s) for d in ('doorkey', 'fourrooms') for a in ('ppo', 'a2c', 'weakppo') for s in (0, 1)]
    if what == 'smoke': runs = [('taxi', 'dqn', 0), ('doorkey', 'ppo', 0)]
    for d, a, s in runs:
        for sh in (False, True):
            if what == 'smoke' and sh: continue
            c = f.spawn(d, a, sh, s, 0.02 if what == 'smoke' else 1.0)
            calls.append({'fn': 'train_one', 'domain': d, 'algo': a, 'shaped': sh, 'seed': s, 'call_id': c.object_id}); print(calls[-1], flush=True)
json.dump(calls, open(out, 'w'), indent=1); print(len(calls), 'calls ->', out)
