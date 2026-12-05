# Audit inputs for 2606.17541 Table 8 (tie rates)

This folder holds the inputs only: the paper text, the raw data (or pinned download instructions), and the rebuilt SGRL rollouts.
There are no tie-rate computations or results here; building those is the auditor's job.

## 1. Claim card (hackathon), verbatim
- **Claim:** "On AgentBoard trajectories (6 tasks, 12 models), the trajectory preferences LR, RPP and IPP tie on 33.3%, 34.9% and 36.1% of instance-level comparisons. Success rate ties on 78.9% and partial return, the strongest scalar baseline, on 43.5%. Averaged over all five benchmarks, ties fall from 74.9% (SR) and 49.7% (PR) to 33.9-35.1%."
- **Task:** "Recompute tie rates on saved AgentBoard trajectories and the five-benchmark macro average, preserving comparison units and filters."
- **Metric:** "Tie rate: % of instance-level system-pair comparisons with zero preference, lower is better. Computed exactly with no error bars, averaged over tasks within a benchmark."
- **Falsified if:** "Recomputing tie rates on the public AgentBoard logs, RPP (or LR) ties on about as many comparisons as PR (e.g. a gap under 5 percentage points), or SR's tie rate is far below about 79%."
- **Source:** "Table 8, page 19 (appendix)".

## 2. Paper text
`paper/paper_excerpts.md` holds verbatim excerpts:
- Section 3: definitions of f(t), g(R), SR, PR, SPL, LR, RPP and IPP.
- Sections 4.1 and 4.2: data and evaluation measures.
- The Section 5 sensitivity paragraph.
- Table 4: dataset statistics.
- Appendix B and B.1: data sources, the "remove tasks with fewer than 30 task instances" filter, and the SGRL construction.
- Appendix E.1: Table 8.

Table 8 as printed (tie rate, %):

| | AB | TAC | OHI | TALES | SGRL | Mean |
|---|---|---|---|---|---|---|
| SR | 78.88 | 80.88 | 74.56 | 84.05 | 56.1 | 74.9 |
| PR | 43.49 | 49.78 | 74.56 | 27.61 | 53.08 | 49.71 |
| SPL | 75.87 | 76.01 | 36.77 | 80.73 | 47.74 | 63.42 |
| LR | 33.27 | 32.3 | 36.77 | 22.66 | 44.49 | 33.9 |
| RPP | 34.93 | 34.75 | 36.77 | 23.04 | 44.63 | 34.82 |
| IPP | 36.11 | 34.75 | 36.77 | 23.18 | 44.66 | 35.09 |

The auditor should work out from the paper, independently:
- the comparison unit;
- how per-task rates are averaged;
- which datasets enter the "Mean" column and why;
- how the ≥30-instance filter applies.

## 3. Data sources (pinned)
| Benchmark | Upstream | Pin | In this repo |
|---|---|---|---|
| AgentBoard (AB) | https://huggingface.co/datasets/hkust-nlp/agentboard/resolve/main/data.tar.gz (1,403,423,961 bytes) | file as downloaded | `data/agentboard/baseline_results/`: the complete `data/baseline_results` folder from that tarball (13 model folders × task logs; line format `[EXP] i: [success_rate]: …, [progress_rate]: …, [grounding_acc]: …, [score_state]: [(step, return), …]`) |
| TheAgentCompany (TAC) | https://github.com/TheAgentCompany/experiments, `evaluation/1.0.0` | commit `47f378a0d08e6ea0cd61f1eeaf255567a665a55c` (last commit before 2026-04-12) | `data/tac/evaluation/1.0.0/*/results/*.json` and READMEs, unmodified. Trajectories (~2.5 GB) are not included; fetch them at the pin (see below). `data/tac/tac_per_trajectory_extract.json` holds per-(system, task) counts taken from those trajectories by `extraction_scripts/tac_reduce.py` (several step-count definitions side by side). |
| OpenHands Index (OHI) | https://github.com/OpenHands/openhands-index-results ("downloaded on 11 April 2026") | commit `d0aa8b58d085fbe9156dd9ace28e8e1fe2373548` (2026-04-10 16:29:58 UTC; last commit before 2026-04-12 UTC) | `data/ohi/ohi_archives.tsv`: every `full_archive` URL in `scores.json` at the pin. `data/ohi/per_archive_extract/`: one JSON per (benchmark, model) archive in `results/` (commit0 not fetched), made by `extraction_scripts/ohi_fetch.py`. Each holds the per-instance records (instance_id, attempt, history event counts by source:kind, error, test_result keys/score, metrics) of every `output*.jsonl`, plus the id lists of each `report.json`. The full archives are ~19 GB. |
| TALES | https://huggingface.co/datasets/PEARLS-Lab/TALES-Trajectories ("downloaded on 11 April 2026") | revision `ad42bccb56e35a547ac76585a74aadcce9c5a0cf` (2026-04-08, the latest revision on 11 April 2026; see `data/tales/tales_commits.json`) | Not included (too large for GitHub): `data/jericho/train.parquet` (370,645,268 bytes) and `data/scienceworld/train.parquet` (139,215,456 bytes). |
| SGRL | never released by the authors | n/a | `sgrl_rebuilt/`: our **rebuilt, not exact** regeneration (see section 5) |

Download commands:
```bash
# TALES
for g in jericho scienceworld; do curl -L -o $g.parquet "https://huggingface.co/datasets/PEARLS-Lab/TALES-Trajectories/resolve/ad42bccb56e35a547ac76585a74aadcce9c5a0cf/data/$g/train.parquet"; done
# TAC trajectories (blobless clone + sparse checkout at the pin)
git clone --filter=blob:none --no-checkout https://github.com/TheAgentCompany/experiments tac && cd tac
git sparse-checkout init --no-cone && git sparse-checkout set '/evaluation/1.0.0/*/results/*.json' '/evaluation/1.0.0/*/trajectories/*'
git checkout 47f378a0d08e6ea0cd61f1eeaf255567a665a55c
# OHI raw archives
git clone https://github.com/OpenHands/openhands-index-results ohi && git -C ohi checkout d0aa8b58d085fbe9156dd9ace28e8e1fe2373548
python extraction_scripts/ohi_list.py ohi ohi_archives.tsv      # then curl any URL in the TSV
```

## 4. Data-handling options to consider
The paper does not fully specify how each log becomes a trajectory f(t). These are the options we could see. The list is neutral and not exhaustive.

### TAC
- **System set:** at the pin there are 19 run folders. Systems have 175, 174 or 41 result files. The paper says 16 models and 175 instances.
- **Task names:** some systems use a `-image` suffix and others don't.
- **Terminal return:**
  - checkpoint fraction `final_score.result / final_score.total`;
  - TAC's partial-completion score `0.5·result/total + 0.5·[result == total]`;
  - the mean of per-checkpoint fractions.
- **Success:** full completion, or a return of 1.
- **Step count L:**
  - all events in the trajectory;
  - agent action events only, with or without message/finish/system actions;
  - tool calls;
  - format-specific counts (OWL round lists, MUSE text transcripts);
  - L or L−1 (0-based index).
- **Shape of f(t):** no intermediate rewards. f jumps from 0 to the terminal return at step L.

### OHI
- **Snapshot / model set:** the counts at the pin are gaia 22, swe-bench 22, swe-bench-multimodal 21, swt-bench 20 (one swt model has no `report.json`). The paper's counts are 22 / 21 / 21 / 18, so some models may have been added after the authors' snapshot (see the commit dates in the upstream repo).
- **Success:** `report.json` resolved_ids, or `test_result.score` (gaia).
- **Step count:**
  - ActionEvents;
  - all history events;
  - agent-sourced events;
  - `metrics.iterations`.
- **Repeated attempts per instance:** use the `output.jsonl` record or the critic attempts; for duplicate instance ids, take the last attempt or the first.
- **Missing (model, instance) records:**
  - count them as failures;
  - skip those pairs;
  - restrict to the intersection of instances.
- **Instance counts:** every archive reports 102 swe-bench-multimodal instances; the paper says 103.

### TALES
- **Model column:** the `model` column groups several agent variants (react, zero-shot, …) and seeds. Up to about 15 transcripts per (model, game).
- **Model filter:** some models cover only 1–2 games. The paper says jericho 54 models / 55 games and scienceworld 53 / 30.
- **One trajectory per (model, game):**
  - first transcript by id;
  - a random one;
  - a specific seed;
  - best or worst;
  - an average over transcripts;
  - all transcript pairs.
- **Return:** `score / max_score` from `score_progression`. Options are a running max (to keep f non-decreasing) or the raw value; negative scores are clipped or kept. Success = `score >= max_score`.
- **Comparisons:** pairs of models that both have the game, or only models present on every game.
- Other TALES frameworks in the dataset (textworld, textworldexpress, alfworld) are not part of the paper's TALES benchmark ("two text-adventure environments (Jericho and ScienceWorld)").

### AgentBoard
- **Models:** one model folder (deepseek-67b) has empty `score_state` on most lines. The paper says 12 models; the folder has 13.
- **Task filter:** jericho has 20 instances. tool-operation and webarena logs are uneven or missing.
- **Parsing:** some `success_rate` values are logged as `True`/`False`.
- **Time index:** step or step+1.
- **Levels:** raw float levels or rounded.
- **Ties:** exact equality or a tolerance.

## 5. SGRL: rebuilt, not exact
The authors never released SGRL. We regenerated it from Appendix B.1, and every choice the paper leaves open is disclosed in `sgrl_rebuilt/SGRL_CHOICES.md`.
- **`sgrl_rebuilt/rollouts/{domain}__{system}.json`:** one file per system. `trajs[i]` is the rollout on instance i, holding:
  - `ss`, the return-jump trace as a list of `[t, f]`, with equal credit per subgoal;
  - `sr`, `pr` and `len` (actions taken);
  - per-system mean SR/PR, plus training steps and metadata.
- **`sgrl_rebuilt/rollouts/{domain}__instances.json`:** the reset seed and task-defining tuple for each instance, in index order.
- **`sgrl_rebuilt/generator/`:** the environment, oracle, subgoal-detector, training and rollout code that produced the rollouts (CPU, Modal).
- **`sgrl_rebuilt/modal_logs/`:** per-call summaries of the training and reference runs.

Per-step state logs were not kept; only the detected subgoal traces were saved.

## Licences
- **AgentBoard** data: GPL-2.0 (upstream).
- **TAC** and **OHI** files: copied unmodified from the public upstream repositories at the pinned commits (OHI is MIT).
- **TALES:** not redistributed here.
