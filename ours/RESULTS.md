# 2606.17541 — Table 8 tie rates and the five-benchmark macro average (reproduction)

Claim-card task: *"Recompute tie rates on saved AgentBoard trajectories and the five-benchmark macro average, preserving comparison units and filters."*
AB, TAC, OHI and TALES are recomputed from public logs at pinned versions. **SGRL is rebuilt, not exact**: the original was never released, so it was regenerated from Appendix B.1 (see `SGRL_CHOICES.md`).

## Comparison units and filters (as in the paper)
- Unit: one instance × one unordered system pair. Tie rate = % of units with Δ = 0, exact float equality ("% of instance-level system-pair comparisons with zero preference").
- Per-task rate, then the unweighted mean over a benchmark's tasks ("averaged over tasks within a benchmark").
- Macro Mean = unweighted mean of the 5 benchmark means AB, TAC, OHI, TALES, SGRL. TALES-AA and SGRL-oracle are left out because they are "auxiliary datasets to assess specific measure properties". Check against the paper's own row: (78.88+80.88+74.56+84.05+56.1)/5 = 74.9.
- Filter: "we remove tasks with fewer than 30 task instances" (this drops AgentBoard jericho, which has 20).

## Table 8 (ours | paper), exact equality
| | AB | TAC | OHI | TALES | SGRL (rebuilt) | Mean (5) |
|---|---|---|---|---|---|---|
| SR  | 78.88 \| 78.88 | 80.88 \| 80.88 | 74.53 \| 74.56 | 84.08 \| 84.05 | 60.87 \| 56.10 | **75.85 \| 74.90** |
| PR  | 43.49 \| 43.49 | 49.78 \| 49.78 | 74.53 \| 74.56 | 27.54 \| 27.61 | 51.46 \| 53.08 | **49.36 \| 49.71** |
| SPL | 75.87 \| 75.87 | 76.01 \| 76.01 | 36.78 \| 36.77 | 80.74 \| 80.73 | 51.64 \| 47.74 | 64.21 \| 63.42 |
| LR  | 33.27 \| 33.27 | 32.31 \| 32.30 | 36.78 \| 36.77 | 22.60 \| 22.66 | 38.28 \| 44.49 | **32.65 \| 33.90** |
| RPP | 34.93 \| 34.93 | 35.30 \| 34.75 | 36.78 \| 36.77 | 22.95 \| 23.04 | 39.71 \| 44.63 | **33.93 \| 34.82** |
| IPP | 36.11 \| 36.11 | 35.30 \| 34.75 | 36.78 \| 36.77 | 23.10 \| 23.18 | 40.80 \| 44.66 | **34.42 \| 35.09** |

Exact part (mean of AB/TAC/OHI/TALES, ours vs the paper's columns): SR 79.59/79.59, PR 48.83/48.86, SPL 67.35/67.34, LR 31.24/31.25, RPP 32.49/32.37, IPP 32.82/32.70.
1e-9 tolerance sensitivity (`results/table8_full.json`): five-benchmark Mean SR 75.85, PR 49.43, LR 32.65, RPP 34.24, IPP 35.06. A tolerance raises AB RPP/IPP to 35.52/37.31 and TALES IPP to 24.22, so exact equality is what the paper used.

## Verdict
- **Exact part (AB/TAC/OHI/TALES): reproduced.** AB matches every cell to two decimals. Every other cell is within 0.1 pt, except TAC RPP/IPP at +0.55.
  - Claim-card falsification test on AgentBoard: PR − RPP = 8.57 pt and PR − LR = 10.22 pt, both above the 5 pt bar; SR ties 78.88% (≈79%). **Not falsified.**
- **Full five-benchmark average with rebuilt SGRL: supported qualitatively, not numerically exact.**
  - Mean SR 75.85 vs 74.9; PR 49.36 vs 49.71; LR/RPP/IPP 32.65–34.42 vs 33.9–35.09.
  - The ordering SR > SPL > PR > IPP ≥ RPP ≥ LR holds, and the trajectory measures sit about 15 pt below PR. All of the gap comes from the rebuilt SGRL column (SR +4.8, LR −6.2), which depends on our own trained policies.

## Data versions and choices per benchmark
- **AB** (hkust-nlp/agentboard data.tar.gz):
  - 12 models (deepseek-67b dropped: its score_state is empty), 6 tasks (jericho filtered out at 20 instances).
  - Raw float levels, t = step + 1, IPP with ∞−∞ → 0.
  - Also ran on Modal (`ab_token`): identical output.
- **TAC** (TheAgentCompany/experiments @ 47f378a, evaluation/1.0.0):
  - 16 systems with all 175 results. MUSE (174 results) and the two claude37 runs (41 each) are excluded.
  - Return = official partial score 0.5·result/total + 0.5·[full], reached at the last step.
  - Steps = agent actions.
  - The paper doesn't define steps. Our rule matches SR/PR/SPL exactly, but RPP/IPP come out +0.55; with return = result/total they come out +1.35.
- **OHI** (openhands-index-results @ d0aa8b5, 2026-04-10 16:29 UTC; results/ only; commit0 excluded):
  - Success comes from report.json resolved_ids. Steps = agent ActionEvents.
  - A missing instance counts as a failure.
  - Model counts are matched to Table 4 by dropping Trinity-Large-Thinking (swe-bench), and MiniMax-M2.7 and Nemotron-3-Nano (swt-bench; Nemotron has no report). That gives 22/21/21/18. These were added close to the download date; the reason for dropping them is our inference.
  - Our mm instance count is 102; the paper's is 103.
- **TALES** (PEARLS-Lab/TALES-Trajectories @ ad42bcc, 2026-04-08):
  - Jericho uses 54 models and 55 games; ScienceWorld uses 53 models and 30 tasks. Models covering fewer than half the games are dropped.
  - Each (model, game) trajectory is the mean of the running-max normalised score over all its transcripts. SR means every transcript succeeded.
  - Picking a single transcript gives PR ties around 40%, against 27.6% in the paper. The mean-over-transcripts choice is our inference from that fit; the paper doesn't state it.
- **SGRL**: rebuilt (`SGRL_CHOICES.md`). System counts are 30 / 26 / 20; the paper has 30 / 26 / 18.

## Modal
- Billing summary (this month, metered): 90.80 before → 91.54 after the deploy, spawn and collect. The first reading after collection was 91.60, so the readings lag and get revised; spend is about $0.75–0.80, well under the $10 cap.
- App `traj-eval-repro` (deployed), volume `traj-eval-repro-out`. Calls: 1 AB token run, 2 smoke runs, 3 reference rollouts, 42 training runs (all done). No existing resources were touched.
