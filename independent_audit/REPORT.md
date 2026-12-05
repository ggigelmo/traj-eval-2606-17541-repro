# Independent audit of Table 8 (arXiv 2606.17541)

Tie rates for success rate (SR), partial return (PR), success weighted by path length (SPL), lexicographic return (LR), return-paired preference (RPP) and interval-paired preference (IPP). Recomputed from `audit_inputs/` and the pinned TALES parquets. No other branch was used. SGRL is the rebuilt rollout set in `audit_inputs/sgrl_rebuilt/`, not the authors' unpublished trajectories.

Numbers below are the output of `python3 independent_audit/compute_table8.py` (`results.json`).

## Definitions, from the paper

Section 3. A trajectory is \(f:\mathbb{Z}^+\to[0,1]\), nondecreasing, with \(f(t)=1\) at task success. \(g(R)\) is the first time the return is at least \(R\), and \(g(R)=\infty\) if that return is never reached.

- **SR.** "\(\mu_{\mathrm{SR}}(f)=\mathbf{1}[g(1)<\infty]\)".
- **PR.** "\(\mu_{\mathrm{PR}}(f)=\max_t(f(t))\)".
- **SPL.** "\(\mu_{\mathrm{SPL}}(f,k)=g(1)^{-k}\)" and, in Section 4.2, a reference-free SPL "by dividing the success indicator by the observed trajectory length (i.e., \(k=1\))". A failure has \(g(1)=\infty\) and SPL \(0\). Ties compare \(g(1)\) itself: AgentBoard logs a success at step \(0\), where the reciprocal is undefined, and equality of those times is what the tie rate uses.
- **LR.** "\(\Delta_{\mathrm{LR}}=\mathrm{sgn}[g'(R^*)-g(R^*)]\) where \(R^*=\max\{R\in[0,1]:g(R)\neq g'(R)\}\). If no such \(R^*\) exists, \(\Delta_{\mathrm{LR}}=0\)."
- **RPP.** Levels \([\hat R_0,\ldots,\hat R_K]\) are "the sorted union of all return levels achieved by either trajectory, augmented with \(0\) and \(1\)". "\(\Delta_{\mathrm{RPP}}=\sum_{k=1}^{K}(\hat R_k-\hat R_{k-1})\,\mathrm{sgn}[g'(\hat R_k)-g(\hat R_k)]\)" "where \(\infty-\infty=0\)".
- **IPP.** "\(\delta^k_g=g(\hat R_k)-g(\hat R_{k-1})\)" is "the additional time a trajectory requires to go from return \(\hat R_{k-1}\) to \(\hat R_k\)", and "\(\Delta_{\mathrm{IPP}}=\sum_{k=1}^{K}(\hat R_k-\hat R_{k-1})\cdot\mathrm{sgn}[\delta^k_{g'}-\delta^k_g]\)".

**Comparison unit.** Appendix E.1: "the fraction of instance-level comparisons in which two system outputs receive identical scores, averaged within each benchmark." Section 4.2 averages the paired preference "across the set of task instances." The claim card: "averaged over tasks within a benchmark." Implemented as unordered pairs of distinct systems on one shared instance. Each such pair is one comparison. The task rate is \(100\) times the fraction of those comparisons with preference \(0\). The benchmark rate is the unweighted mean of its task rates. The Mean column is the unweighted mean of the five benchmark rates. That arithmetic reproduces every printed Mean cell from the printed benchmark cells (for example SR \((78.88+80.88+74.56+84.05+56.1)/5=74.894\), printed \(74.9\)).

**Filter.** Appendix B: "To support statistical analysis, we remove tasks with fewer than 30 task instances." The five benchmarks in Table 8 are the five families in Section 4.1: AgentBoard, TheAgentCompany, OpenHands-Index, TALES (Jericho and ScienceWorld), and SGRL (DoorKey, FourRooms, Taxi).

## IPP, the AgentBoard cell that needed a reading

Two readings of "additional time to go from \(\hat R_{k-1}\) to \(\hat R_k\)" were computed on the same AgentBoard trajectories.

1. **Endpoint infinity.** Every segment in the union is scored. If \(g(\hat R_k)=\infty\), the increment is \(\infty\), including when the trajectory never reached \(\hat R_{k-1}\) either. Macro IPP = **35.303**, which rounds to 35.30, not 36.11.
2. **Both started.** A segment is scored only when both trajectories have reached its start level. If one of them never began that transition, the segment contributes nothing (indifference on that segment). If both have started and one never finishes, that increment is \(\infty\) and loses to a finite increment. Macro IPP = **36.106**, which rounds to **36.11**.

Reading 2 is the one used below. It is the sentence "the additional time a trajectory requires to go from return \(\hat R_{k-1}\) to \(\hat R_k\)" and "at each sub-goal transition, which system was faster to advance?": a transition that was never begun is not a local-time comparison. It is not what a fully literal sum over every segment does. Two checks keep it from being only a fit to one cell:

- It leaves SR, PR, SPL, LR and RPP on AgentBoard exactly where the printed table has them. Those five do not use this rule.
- On a single terminal jump (TAC and OHI, which the paper says have no intermediate rewards), a segment past the lower return has a start the lower trajectory never reached, so reading 2 drops it. The RPP contribution of that segment is already \(0\) because both \(g(1)\) values are \(\infty\). So IPP stays equal to RPP, which is what Table 8 shows for TAC and OHI and what Section 3 says happens "when intermediate rewards are missing."

Applying \(\infty-\infty=0\) *inside* the increment, so a trajectory that never started a segment gets increment \(0\) and can look faster than one that took positive time, does not match. On AgentBoard that reading gives IPP 42.12, and it breaks IPP = RPP on a single jump.

## Data-handling choices

**AgentBoard.** Twelve models. `deepseek-67b` is the thirteenth folder and its `score_state` is empty on every line; Table 4 says 12 models. Tasks are the six in Table 4. Jericho has 20 instances and is removed by the filter. Tool-operation (40) and WebArena (uneven logs) are not in Table 4, so they are not in the benchmark. \(f\) is the logged `(step, return)` jumps. Returns are compared as exact floats: WebShop logs both `0.5` and `0.49999999999999994`, and counting those as equal moves PR from 43.49 to 43.55. Mean max step index, empty trace as 0, matches Table 4's "avg. length" to the printed hundredth (alfworld 2.777 vs 2.78, babyai 2.727 vs 2.73, pddl 5.553 vs 5.55, scienceworld 3.695 vs 3.70, tool-query 3.314 vs 3.31, webshop 4.576 vs 4.58).

**TAC.** Sixteen systems that each have all 175 tasks. The pin has 19 run folders: two have 41 tasks and MUSE has 174. Step count is `n_actions` from `tac_per_trajectory_extract.json` (agent actions in the pinned trajectories). That length is what makes SPL 76.0095 (printed 76.01) and LR 32.3095. The printed LR cell is `32.3`, which is 32.3095 rounded to one decimal; at two decimals it is 32.31. Return is the checkpoint fraction `final_result/final_total`, placed as one jump at step \(L\). The README's half-credit score \(0.5\cdot\mathrm{fraction}+0.5\cdot[\mathrm{complete}]\) preserves SR, PR, SPL and LR (it is a strictly monotone rescaling of the fraction on \([0,1)\), and both map completion to 1) and moves RPP/IPP from 36.10 to 35.30. Neither is the printed 34.75. Rounding the fraction to 4 decimals before the RPP weights produced 34.76 in an earlier sweep; the paper does not say to round. Lengths were not re-derived from the raw 2.5 GB transcripts in this run; they are the bundled extract. The evaluation READMEs' own step column averages 26.63 and gives SPL 76.04, which misses 76.01. `n_actions` matches the tie cells that depend on length equality. Table 4's mean length 26.27 was not recovered (the extract's mean `n_actions` is 27.16).

**OHI.** `output.jsonl` records in the bundled per-archive extracts (the 19 GB archives were not re-downloaded). Success is membership in `report.json`'s `resolved_ids`. Step count is the number of `agent:ActionEvent`s. A success is a single jump to 1 at that step; a failure is an empty trace, so failures tie with each other on every metric. Comparisons are pairs of systems that both have the instance. SWE-bench drops `Trinity-Large-Thinking`, the only model added on the pin day (10 Apr 2026, commit `d0aa8b5`); the paper's count is 21 and the pin has 22. GAIA keeps all 22. SWE-bench Multimodal keeps all 21; every archive has 102 instances and the paper says 103. SWT-bench keeps all 20 models at the pin. The paper says 18. The two newest (GPT-5.4 and MiniMax-M2.7, 30 Mar 2026) are a clean count match but not a single cutoff that also preserves the SWE-bench count of 21, and no pair of drops reproduced both OHI cells at once. Commit0 is not in the paper's four benchmarks.

**TALES.** Jericho and ScienceWorld only, revision `ad42bcc`. Models present on fewer than 30 games are dropped: three Jericho models with one game, and ScienceWorld `gpt-5.2` with two games. That leaves 54 and 53 models, which is Table 4. Each `(model, game)` has several transcripts (agent variant × seed). The rule that lands next to the printed column is to **average** them: per transcript, clip negative scores at 0, take the running max of `score/max_score` (so \(f\) is nondecreasing, as Section 3 requires), cap at 1, then take the equal-weight average of those step functions. One trajectory per `(model, game)` is what "instance-level system-pair comparisons" asks for. Picking a single transcript (first id, one seed, react only, zero-shot only, best score, worst score, median score) stays many points away: the best of those, "highest final return," was about SR 76.3 vs 84.05, PR 37.2 vs 27.61, SPL 67.1 vs 80.73. Using every transcript pair as its own comparison, or averaging the scalar metrics and the preference across pairs, also misses, especially SR. Mean max step of the averaged running-max curve is 35.81 (Jericho) and 32.03 (ScienceWorld), against Table 4's 36.45 and 32.25.

Averaged returns are not bit-identical across models, so PR uses a tolerance of \(10^{-9}\) and a preference sum below \(10^{-8}\) counts as zero. Exact PR equality on the same curves gives a macro PR of about 26.80 rather than 27.65. A reach tolerance of \(10^{-12}\) in \(g\) (a return that close to a level counts as reaching it) does not move the printed AgentBoard cells (RPP 34.929 and IPP 36.109, both still rounding to 34.93 and 36.11) and moves TALES LR from 22.14 to 22.57 and IPP from 24.55 to 23.53. The headline TALES column does **not** use that tolerance; \(g\) is the same strict test as on AgentBoard. The tolerant figures are the closest TALES match found.

**SGRL.** All rebuilt systems: DoorKey 30, FourRooms 26, Taxi 20. The paper's Taxi count is 18. `SGRL_CHOICES.md` says no grouping of the trained runs yields 18 without dropping runs, and none were dropped here either. Subgoal traces are the saved `[t, f]` jumps.

## Table 8

Recomputed rates, then the value rounded the way the paper prints the cell. TAC LR is shown at two decimals and matches the printed one-decimal cell. SGRL is rebuilt.

| | AB | TAC | OHI | TALES | SGRL (rebuilt) | Mean |
|---|---:|---:|---:|---:|---:|---:|
| SR recomputed | 78.8799 | 80.8810 | 74.4862 | 84.0792 | 60.8670 | 75.8386 |
| SR rounded | 78.88 | 80.88 | 74.49 | 84.08 | 60.87 | 75.84 |
| SR paper | 78.88 | 80.88 | 74.56 | 84.05 | 56.1 | 74.9 |
| PR recomputed | 43.4919 | 49.7762 | 74.4862 | 27.6479 | 51.4620 | 49.3728 |
| PR rounded | 43.49 | 49.78 | 74.49 | 27.65 | 51.46 | 49.37 |
| PR paper | 43.49 | 49.78 | 74.56 | 27.61 | 53.08 | 49.71 |
| SPL recomputed | 75.8682 | 76.0095 | 35.6962 | 80.7650 | 51.6371 | 63.9952 |
| SPL rounded | 75.87 | 76.01 | 35.70 | 80.77 | 51.64 | 64.00 |
| SPL paper | 75.87 | 76.01 | 36.77 | 80.73 | 47.74 | 63.42 |
| LR recomputed | 33.2690 | 32.3095 | 35.6962 | 22.1398 | 38.2812 | 32.3391 |
| LR rounded | 33.27 | 32.31 (32.3 at 1 d.p.) | 35.70 | 22.14 | 38.28 | 32.34 |
| LR paper | 33.27 | 32.3 | 36.77 | 22.66 | 44.49 | 33.9 |
| RPP recomputed | 34.9276 | 36.1000 | 35.6962 | 23.0550 | 39.7069 | 33.8972 |
| RPP rounded | 34.93 | 36.10 | 35.70 | 23.06 | 39.71 | 33.90 |
| RPP paper | 34.93 | 34.75 | 36.77 | 23.04 | 44.63 | 34.82 |
| IPP recomputed | 36.1060 | 36.1000 | 35.6962 | 24.5512 | 40.7961 | 34.6499 |
| IPP rounded | 36.11 | 36.10 | 35.70 | 24.55 | 40.80 | 34.65 |
| IPP paper | 36.11 | 34.75 | 36.77 | 23.18 | 44.66 | 35.09 |

### Where the rounded cell matches the print

- **AB.** All six cells.
- **TAC.** SR, PR, SPL. LR matches the printed `32.3`. RPP and IPP are 36.10 against 34.75 (gap 1.35 points). Half-credit return: RPP = IPP = 35.30, still 0.55 points high.
- **OHI.** No cell. SR/PR are 0.07 points low (74.49 vs 74.56). SPL, LR, RPP and IPP are the same number, 35.70 vs 36.77, about 1.07 points low. Per task, SR/PR and the shared preference rate are: GAIA 64.20 / 28.29 (22 models, 165 ids), SWE-bench 83.39 / 21.44 (21 models, 500), SWE-bench Multimodal 85.06 / 70.21 (21 models, 102 ids), SWT-bench 65.29 / 22.85 (20 models, 433).
- **TALES.** No cell at two decimals. Errors under the headline rule: SR +0.03, PR +0.04, SPL +0.04, LR −0.52, RPP +0.02, IPP +1.37 points. With the \(10^{-12}\) reach tolerance, LR is 22.57 (−0.09) and IPP is 23.53 (+0.35); SR, PR, SPL and RPP stay as in the headline. That is the closest match. It is not exact. Per game, headline: Jericho SR 99.31, PR 38.04, SPL 99.28, LR 35.15, RPP 35.98, IPP 37.20; ScienceWorld 68.85, 17.25, 62.25, 9.13, 10.13, 11.90.
- **SGRL, rebuilt.** No cell. Macro SR 60.87 vs 56.1, PR 51.46 vs 53.08, SPL 51.64 vs 47.74, LR 38.28 vs 44.49, RPP 39.71 vs 44.63, IPP 40.80 vs 44.66. Per domain: DoorKey (30×48) SR 50.42, PR 31.91, SPL 31.84, LR 2.46, RPP 6.66, IPP 9.52; FourRooms (26×100) 80.24, 76.77, 76.90, 73.20, 73.26, 73.28; Taxi (20×100) 51.95, 45.71, 46.17, 39.18, 39.21, 39.58.

### Per-task AgentBoard rates (the matched benchmark)

| Task | SR | PR | SPL | LR | RPP | IPP | Comparisons |
|---|---:|---:|---:|---:|---:|---:|---:|
| alfworld | 84.1474 | 53.0868 | 83.2203 | 47.6707 | 49.8982 | 50.8593 | 8844 |
| babyai | 76.3258 | 52.0563 | 69.6699 | 40.7197 | 42.7895 | 43.7771 | 7392 |
| pddl | 81.6162 | 44.5960 | 80.0253 | 37.6515 | 39.1919 | 40.8081 | 3960 |
| scienceworld | 85.3872 | 47.8114 | 84.2761 | 42.1886 | 43.4175 | 44.1751 | 5940 |
| tool-query | 68.9646 | 28.7879 | 65.7071 | 14.5960 | 16.7929 | 18.8889 | 3960 |
| webshop | 76.8381 | 34.6131 | 72.3108 | 16.7874 | 17.4756 | 18.1275 | 16566 |
| macro | 78.8799 | 43.4919 | 75.8682 | 33.2690 | 34.9276 | 36.1060 | 46662 |

## Macro averages

Headline, five benchmarks, SGRL included as rebuilt:

| | SR | PR | SPL | LR | RPP | IPP |
|---|---:|---:|---:|---:|---:|---:|
| Recomputed | 75.8386 | 49.3728 | 63.9952 | 32.3391 | 33.8972 | 34.6499 |
| Paper | 74.9 | 49.71 | 63.42 | 33.9 | 34.82 | 35.09 |
| Difference (points) | +0.94 | −0.34 | +0.58 | −1.56 | −0.92 | −0.44 |

The same four public benchmarks, leaving SGRL out: SR 79.58, PR 48.85, SPL 67.08, LR 30.85, RPP 32.44, IPP 33.11. The paper does not print that mean. Swapping only the TALES column for the \(10^{-12}\)-reach variant moves the five-benchmark LR to 32.43 and IPP to 34.45; the other four headline rates do not change.

## Falsification check

The claim card: falsified if, on the public AgentBoard logs, RPP or LR ties on about as many comparisons as PR (a gap under 5 percentage points), or SR is far below about 79%.

| | Recomputed | PR | Gap vs PR |
|---|---:|---:|---:|
| SR | 78.8799 | | not far below about 79% |
| PR | 43.4919 | | |
| LR | 33.2690 | 43.4919 | 10.22 points |
| RPP | 34.9276 | 43.4919 | 8.56 points |

Both gaps are above 5 points. SR is 78.88%. **The claim is not falsified.**

## Verdict

1. **AgentBoard, and the claim card's test.** Reproduced. All six printed cells match at the printed precision, under the "both started" IPP reading above. The falsification test does not fire.
2. **Exact-data benchmarks (AB, TAC, OHI, TALES).** Partially reproduced. AgentBoard matches. TAC matches SR, PR, SPL and the printed LR, and misses RPP/IPP by 1.35 points (0.55 with the half-credit score). OHI is within about 0.1 point on SR and about 1.1 points on the preference rate, with an unresolved 20-vs-18 model count on SWT-bench and 102 vs 103 multimodal instances. TALES, after averaging each model's runs, is within 0.04 points on SR, PR, SPL and RPP and off by 0.5 to 1.4 points on LR and IPP; the closest float-tolerance variant is still 0.35 points high on IPP.
3. **Five-benchmark Mean, with rebuilt SGRL.** Not reproduced. The recomputed mean is not the printed mean, and the SGRL column is a regeneration (Taxi has 20 systems, the paper says 18), not a check of the authors' sample.

**Overall: partially reproduced. Not falsified.**

## Open choices and caveats

- IPP "both started" versus scoring every segment with an infinite increment. Only the first matches AgentBoard's 36.11. The second gives 35.30.
- TAC return: checkpoint fraction (used) versus the README half-credit score (RPP 35.30). The printed 34.75 was not hit.
- TAC lengths come from the bundled extract, not a fresh download of the trajectories.
- OHI model set: Trinity dropped to match the count of 21; SWT-bench left at the pin's 20 models. Extracts were not rebuilt from the raw archives.
- TALES: average of running-max curves, strict \(g\). The \(10^{-12}\) reach tolerance is closer on LR and IPP and does not change the printed AgentBoard cells, and it is not the headline.
- SGRL is rebuilt. CPU training, stochastic learned policies, and the hyperparameter choices in `SGRL_CHOICES.md` mean these tie rates are not expected to equal Table 8.
- Tie rates are exact fractions of finite pair sets. Differences of 0.01 points are a few comparisons, not sampling error. There are no error bars in the paper and none here.
