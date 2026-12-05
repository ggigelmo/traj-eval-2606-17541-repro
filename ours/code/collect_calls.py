"""Collect results of spawned calls by call_id (non-blocking unless --wait)."""
import sys, json, modal
calls = json.load(open(sys.argv[1])); wait = '--wait' in sys.argv; res = []
for c in calls:
    fc = modal.FunctionCall.from_id(c['call_id'])
    try: r = fc.get(timeout=None if wait else 0); res.append(c | {'status': 'done', 'result': r})
    except TimeoutError: res.append(c | {'status': 'pending'})
    except Exception as e: res.append(c | {'status': 'error', 'error': repr(e)[:500]})
json.dump(res, open(sys.argv[1].replace('.json', '_results.json'), 'w'), indent=1)
from collections import Counter; print(Counter(r['status'] for r in res))
for r in res:
    if r['status'] == 'error': print('ERR', {k: r[k] for k in r if k not in ('result',)})
