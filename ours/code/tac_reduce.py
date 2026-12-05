"""Reduce TheAgentCompany evaluation/1.0.0 (pinned commit 47f378a, last commit before 2026-04-12) to per-(system, task) records.
Step counts per trajectory format (candidate step definitions are all kept; the one used is chosen in tac_ties.py):
  OpenHands event lists (.json/.json.gz): events with an 'action' key from source 'agent' (n_actions), also excluding
  'system'/'message'/'recall' actions (n_tool_actions), and all events (n_events).
  OWL (list of rounds): rounds (n_actions) and tool calls (n_tool_actions). MUSE (.txt): ASSISTANT MESSAGE blocks."""
import json, gzip, glob, os, sys, re, collections
ROOT = sys.argv[1]; OUT = sys.argv[2]
NONTOOL = {'system', 'message', 'recall'}
def steps_of(d, task):
    for ext in ('.json.gz', '.json', '.txt'):
        f = d + f'trajectories/traj_{task}{ext}'
        if not os.path.exists(f): continue
        if ext == '.txt':
            s = open(f, errors='replace').read()
            n = len(re.findall(r'^\d+\. \| =+ ASSISTANT MESSAGE', s, re.M))
            return dict(fmt='muse_txt', n_events=len(re.findall(r'^\d+\. \| =+', s, re.M)), n_actions=n, n_tool_actions=n, kinds={})
        ev = json.load(gzip.open(f) if ext == '.json.gz' else open(f))
        if ev and isinstance(ev[0], dict) and 'tool_calls' in ev[0] and 'assistant' in ev[0]:
            return dict(fmt='owl', n_events=len(ev), n_actions=len(ev), n_tool_actions=sum(len(e.get('tool_calls') or []) for e in ev), kinds={})
        c = collections.Counter()
        for e in ev:
            if isinstance(e, dict):
                c[('A:' + str(e['action'])) if 'action' in e else ('O:' + str(e.get('observation')))] += 1 if 'action' not in e else 0
                if 'action' in e: c[f"{e.get('source')}:A:{e['action']}"] += 1
        acts = sum(v for k, v in c.items() if k.startswith('agent:A:'))
        tools = sum(v for k, v in c.items() if k.startswith('agent:A:') and k[8:] not in NONTOOL)
        return dict(fmt='openhands', n_events=len(ev), n_actions=acts, n_tool_actions=tools, kinds=dict(c))
    return dict(fmt=None, n_events=None, n_actions=None, n_tool_actions=None, kinds={})
recs = []
for d in sorted(glob.glob(f'{ROOT}/evaluation/1.0.0/*/')):
    sysname = os.path.basename(d.rstrip('/'))
    for rf in sorted(glob.glob(d + 'results/eval_*.json')):
        task = os.path.basename(rf)[5:-5]
        r = json.load(open(rf))
        recs.append(dict(system=sysname, task=task, final_total=r['final_score']['total'], final_result=r['final_score']['result'],
                         checkpoints=[(c_['result'], c_['total']) for c_ in r.get('checkpoints', [])]) | steps_of(d, task))
json.dump(recs, open(OUT, 'w'))
print(len(recs), 'records', collections.Counter(r['fmt'] for r in recs))
