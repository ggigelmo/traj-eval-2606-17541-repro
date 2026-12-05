"""Five-benchmark macro average (AB, TAC, OHI, TALES, SGRL; unweighted mean of benchmark means) and the claim-card falsification test."""
import json, sys
ORDER = ['SR', 'PR', 'SPL', 'LR', 'RPP', 'IPP']
PAPER = {'AB': [78.88, 43.49, 75.87, 33.27, 34.93, 36.11], 'TAC': [80.88, 49.78, 76.01, 32.3, 34.75, 34.75], 'OHI': [74.56, 74.56, 36.77, 36.77, 36.77, 36.77],
         'TALES': [84.05, 27.61, 80.73, 22.66, 23.04, 23.18], 'SGRL': [56.1, 53.08, 47.74, 44.49, 44.63, 44.66], 'Mean': [74.9, 49.71, 63.42, 33.9, 34.82, 35.09]}
R = 'results/'
ab = json.load(open(R + 'ab_12m_tol0.0.json'))['mean']
ab9 = json.load(open(R + 'ab_12m_tol1e-09.json'))['mean']
tac = json.load(open(R + 'tac_variants.json')); ohi = json.load(open(R + 'ohi_variants.json')); tales = json.load(open(R + 'tales_variants.json')); sgrl = json.load(open(R + 'sgrl_ties.json'))
def table(tol):
    t9 = tol > 0
    return {'AB': ab9 if t9 else ab, 'TAC': tac[f'return=official|tol={tol}']['mean'], 'OHI': ohi[f'paper_counts|missing=fail|tol={tol}']['mean'],
            'TALES': tales[f'mean_over_transcripts|tol={tol}']['mean'], 'SGRL': sgrl[f'tol={tol}']['mean']}
out = {}
for tol in (0.0, 1e-9):
    T = table(tol)
    T['Mean'] = {k: sum(T[b][k] for b in ('AB', 'TAC', 'OHI', 'TALES', 'SGRL')) / 5 for k in ORDER}
    T['Mean4_exact_part'] = {k: sum(T[b][k] for b in ('AB', 'TAC', 'OHI', 'TALES')) / 4 for k in ORDER}
    out[f'tol={tol}'] = T
    print(f'\n== tol={tol}  (ours | paper | diff)')
    print('     ' + ''.join(f'{b:>22s}' for b in ('AB', 'TAC', 'OHI', 'TALES', 'SGRL*', 'Mean')))
    for i, k in enumerate(ORDER):
        print(f'{k:5s}' + ''.join(f'{T[b][k]:7.2f}|{PAPER[b][i]:6.2f}|{T[b][k]-PAPER[b][i]:+6.2f} ' for b in ('AB', 'TAC', 'OHI', 'TALES', 'SGRL', 'Mean')))
ab = out['tol=0.0']['AB']
fals = {'AB_PR_minus_RPP_pp': ab['PR'] - ab['RPP'], 'AB_PR_minus_LR_pp': ab['PR'] - ab['LR'], 'AB_SR_tie': ab['SR'],
        'falsified': (ab['PR'] - ab['RPP'] < 5) or (ab['PR'] - ab['LR'] < 5) or (ab['SR'] < 70)}
print('\nFalsification (claim card, AgentBoard):', fals)
paper4 = {k: sum(PAPER[b][i] for b in ('AB', 'TAC', 'OHI', 'TALES')) / 4 for i, k in enumerate(ORDER)}
print('4-benchmark exact-part mean (ours vs paper-derived):', {k: (round(out['tol=0.0']['Mean4_exact_part'][k], 2), round(paper4[k], 2)) for k in ORDER})
out['falsification'] = fals; out['paper'] = PAPER; out['paper_4bench_mean'] = paper4
json.dump(out, open(R + 'table8_full.json', 'w'), indent=1)
