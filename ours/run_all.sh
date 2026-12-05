#!/usr/bin/env bash
# Full reproduction of 2606.17541 Table 8 tie rates + five-benchmark macro average.
# AB / TAC / OHI / TALES are recomputed from public logs at pinned versions; SGRL is REBUILT, NOT EXACT (original never released).
# Needs: python3.13 venv with requirements.txt, git, curl. SGRL step needs a Modal account (CPU only; ~$1).
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p data logs results logs/modal
PY=${PY:-$(command -v python || command -v python3)}
TALES_COMMIT=ad42bccb56e35a547ac76585a74aadcce9c5a0cf   # PEARLS-Lab/TALES-Trajectories, 2026-04-08 (latest on 11 April 2026)
OHI_COMMIT=d0aa8b58d085fbe9156dd9ace28e8e1fe2373548     # OpenHands/openhands-index-results, 2026-04-10 16:29 UTC (last before 12 April)
TAC_COMMIT=47f378a0d08e6ea0cd61f1eeaf255567a665a55c     # TheAgentCompany/experiments, last commit before 2026-04-12

# 1. AgentBoard
if [ ! -d data/agentboard/baseline_results ]; then
  curl -L -o data/agentboard.tar.gz https://huggingface.co/datasets/hkust-nlp/agentboard/resolve/main/data.tar.gz
  mkdir -p data/agentboard && tar -xzf data/agentboard.tar.gz -C data/agentboard --strip-components=1 data/baseline_results
fi
(cd results && $PY ../code/table8_agentboard.py ../data/agentboard/baseline_results            | tee ../logs/ab_tol0.log      && mv table8_ab_12m_tol0.0.json ab_12m_tol0.0.json)
(cd results && $PY ../code/table8_agentboard.py ../data/agentboard/baseline_results --tol 1e-9 | tee ../logs/ab_tol1e-9.log   && mv table8_ab_12m_tol1e-09.json ab_12m_tol1e-09.json)
(cd results && $PY ../code/table8_agentboard.py ../data/agentboard/baseline_results --with-deepseek | tee ../logs/ab_13m_tol0.log && mv table8_ab_13m_tol0.0.json ab_13m_tol0.0.json)

# 2. TheAgentCompany
if [ ! -d data/tac/evaluation ]; then
  git clone --filter=blob:none --no-checkout https://github.com/TheAgentCompany/experiments data/tac
  git -C data/tac sparse-checkout init --no-cone
  git -C data/tac sparse-checkout set '/evaluation/1.0.0/*/results/*.json' '/evaluation/1.0.0/*/README.md' '/evaluation/1.0.0/*/trajectories/*'
  git -C data/tac checkout -q $TAC_COMMIT
fi
mkdir -p data/reduced
$PY code/tac_reduce.py data/tac data/reduced/tac.json | tee logs/tac_reduce.log
$PY code/tac_ties.py data/reduced/tac.json results/tac_variants.json | tee logs/tac_ties.log

# 3. OpenHands-Index (~19 GB streamed, raw archives not kept)
[ -d data/ohi ] || { git clone https://github.com/OpenHands/openhands-index-results data/ohi; git -C data/ohi checkout -q $OHI_COMMIT; }
$PY code/ohi_list.py data/ohi data/ohi_archives.tsv
$PY code/ohi_fetch.py data/ohi_archives.tsv data/ohi_reduced | tee logs/ohi_fetch.log
$PY code/ohi_ties.py data/ohi_reduced results/ohi_variants.json | tee logs/ohi_ties.log

# 4. TALES
mkdir -p data/tales
for g in jericho scienceworld; do
  [ -f data/tales/$g.parquet ] || curl -L -o data/tales/$g.parquet "https://huggingface.co/datasets/PEARLS-Lab/TALES-Trajectories/resolve/$TALES_COMMIT/data/$g/train.parquet"
done
$PY code/tales_ties.py data/tales results/tales_variants.json | tee logs/tales_ties.log

# 5. SGRL (rebuilt, not exact) on Modal CPU: deploy, spawn, collect, then download rollouts
if [ "${SKIP_SGRL_TRAINING:-0}" != 1 ]; then
  (cd code && modal deploy modal_app.py) | tee logs/modal_deploy.log
  $PY code/spawn_deployed.py ab    logs/modal/calls_ab.json
  $PY code/spawn_deployed.py ref   logs/modal/calls_ref.json
  $PY code/spawn_deployed.py train logs/modal/calls_train.json
  $PY code/collect_calls.py logs/modal/calls_ab.json --wait
  $PY code/collect_calls.py logs/modal/calls_ref.json --wait
  $PY code/collect_calls.py logs/modal/calls_train.json --wait
  modal volume get --force traj-eval-repro-out sgrl data/sgrl_out
fi
$PY code/sgrl_ties.py data/sgrl_out/sgrl results/sgrl_ties.json | tee logs/sgrl_ties.log

# 6. Five-benchmark macro average + claim-card falsification test
$PY code/macro.py | tee logs/macro.log
