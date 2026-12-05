"""List full_archive URLs from OpenHands-Index results/*/scores.json at the pinned commit -> TSV (model, benchmark, url).
alternative_agents/ rows are prefixed 'alternative' and skipped by ohi_fetch.py."""
import json, glob, os, sys
root, out = sys.argv[1], sys.argv[2]; rows = []
for sub in ('results', 'alternative_agents'):
    for f in sorted(glob.glob(f'{root}/{sub}/**/scores.json', recursive=True)):
        m = os.path.relpath(os.path.dirname(f), f'{root}/{sub}')
        for e in json.load(open(f)):
            if e.get('full_archive'): rows.append(((('alternative_agents/' + m) if sub != 'results' else m), e['benchmark'], e['full_archive']))
open(out, 'w').write(''.join('\t'.join(r) + '\n' for r in rows)); print(len(rows), 'rows')
