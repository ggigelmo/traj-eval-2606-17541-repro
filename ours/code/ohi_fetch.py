"""Download every OpenHands-Index full_archive (results/ at the pinned commit) and reduce it to per-instance records.
Keeps: instance_id, resolved flag (report.json), history event counts by kind/source. Raw archives are not kept."""
import json, sys, os, tarfile, subprocess, collections, io, urllib.request, time
OUT = sys.argv[2]; TSV = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rows = [l.rstrip('\n').split('\t') for l in open(TSV)]
rows = [r for r in rows if not r[0].startswith('alternative') and r[1] != 'commit0']
def reduce_member(f):
    recs = []
    for line in f:
        if not line.strip(): continue
        x = json.loads(line)
        h = x.get('history') or []
        c = collections.Counter(f"{e.get('source')}:{e.get('kind') or e.get('action') or e.get('observation') or 'na'}" for e in h if isinstance(e, dict))
        tr = x.get('test_result') or {}
        recs.append(dict(instance_id=x.get('instance_id'), attempt=x.get('attempt'), n_history=len(h), kinds=dict(c),
                         error=(str(x.get('error'))[:200] if x.get('error') else None),
                         test_result_keys=sorted(tr.keys()) if isinstance(tr, dict) else None,
                         tr_score=(tr.get('score') if isinstance(tr, dict) else None),
                         tr_report={k: v for k, v in (tr.get('report') or {}).items() if not isinstance(v, (list, dict))} if isinstance(tr, dict) and isinstance(tr.get('report'), dict) else None,
                         metrics_iters=(x.get('metrics') or {}).get('iterations') if isinstance(x.get('metrics'), dict) else None))
    return recs
for model, bench, url in rows:
    dst = f"{OUT}/{bench}__{model}.json"
    if os.path.exists(dst): continue
    t0 = time.time()
    try:
        p = subprocess.Popen(['curl', '-sL', '--retry', '3', url], stdout=subprocess.PIPE)
        out = {'model': model, 'benchmark': bench, 'url': url, 'files': {}, 'reports': {}}
        with tarfile.open(fileobj=p.stdout, mode='r|gz') as tf:
            for m in tf:
                name = m.name
                base = os.path.basename(name)
                if not m.isfile(): continue
                if '/logs/' in name or '/conversations/' in name: continue
                if base.endswith('.jsonl') and base.startswith('output') and base != 'output.swebench.jsonl':
                    out['files'][name] = reduce_member(tf.extractfile(m))
                elif base in ('report.json',) or base.endswith('report.json'):
                    try:
                        r = json.load(tf.extractfile(m)); out['reports'][name] = {k: v for k, v in r.items() if k in ('resolved_ids', 'unresolved_ids', 'completed_ids', 'error_ids', 'submitted_ids', 'empty_patch_ids', 'incomplete_ids', 'total_instances', 'resolved_instances')} if isinstance(r, dict) else None
                    except Exception as e: out['reports'][name] = {'error': str(e)}
        p.wait()
        json.dump(out, open(dst, 'w'))
        print(model, bench, 'ok', {k: len(v) for k, v in out['files'].items()}, list(out['reports']), f'{time.time()-t0:.0f}s', flush=True)
    except Exception as e:
        print(model, bench, 'FAILED', repr(e), flush=True)
