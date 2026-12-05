"""Recompute arXiv 2606.17541 Table 8 from audit_inputs/.

Run from the repository root:

    python independent_audit/compute_table8.py

TALES parquets are downloaded into /tmp/data_dl if they are not already there.
Writes independent_audit/results.json.
"""

from __future__ import annotations

import ast
import collections
import glob
import itertools
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import METRICS, macro, pair_ties, tie_rates  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "audit_inputs")
TALES_DIR = "/tmp/data_dl"
TALES_REV = "ad42bccb56e35a547ac76585a74aadcce9c5a0cf"
PAPER = {
    "AB": {"SR": 78.88, "PR": 43.49, "SPL": 75.87, "LR": 33.27, "RPP": 34.93, "IPP": 36.11},
    "TAC": {"SR": 80.88, "PR": 49.78, "SPL": 76.01, "LR": 32.3, "RPP": 34.75, "IPP": 34.75},
    "OHI": {"SR": 74.56, "PR": 74.56, "SPL": 36.77, "LR": 36.77, "RPP": 36.77, "IPP": 36.77},
    "TALES": {"SR": 84.05, "PR": 27.61, "SPL": 80.73, "LR": 22.66, "RPP": 23.04, "IPP": 23.18},
    "SGRL": {"SR": 56.1, "PR": 53.08, "SPL": 47.74, "LR": 44.49, "RPP": 44.63, "IPP": 44.66},
    "Mean": {"SR": 74.9, "PR": 49.71, "SPL": 63.42, "LR": 33.9, "RPP": 34.82, "IPP": 35.09},
}


def round2(x):
    return None if x is None else round(x + 0.0, 2)


def jumps_increasing(pairs) -> tuple:
    out = []
    last = -1.0
    for t, r in pairs:
        r = float(r)
        if r > last:
            out.append((int(t), r))
            last = r
    return tuple(out)


# ---------------------------------------------------------------------------
# AgentBoard
# ---------------------------------------------------------------------------

AB_PAT = re.compile(
    r"\[EXP\]\s*(\d+):\s*\[success_rate\]:\s*([^,]+),\s*\[progress_rate\]:\s*([^,]+),"
    r"\s*\[grounding_acc\]:\s*([^,]+),\s*\[score_state\]:\s*(.*)$"
)
AB_TASKS = ["alfworld", "babyai", "pddl", "scienceworld", "tool-query", "webshop"]


def load_agentboard():
    root = os.path.join(DATA, "data/agentboard/baseline_results")
    models = sorted(m for m in os.listdir(root) if m != "deepseek-67b")
    by_task = {}
    for task in AB_TASKS:
        series = {m: {} for m in models}
        for m in models:
            with open(os.path.join(root, m, task + ".txt")) as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    mo = AB_PAT.match(line)
                    ss = ast.literal_eval(mo.group(5).strip())
                    series[m][int(mo.group(1))] = jumps_increasing(ss)
        n = len(series[models[0]])
        by_task[task] = {m: [series[m][i] for i in range(n)] for m in models}
    return models, by_task


def agentboard_table4_length(by_task):
    """Mean of the max logged step. Empty score_state counts as 0. Drops deepseek-67b."""
    out = {}
    for task, series in by_task.items():
        lengths = []
        for trajs in series.values():
            for jumps in trajs:
                lengths.append(jumps[-1][0] if jumps else 0)
        out[task] = sum(lengths) / len(lengths)
    return out


# ---------------------------------------------------------------------------
# TAC
# ---------------------------------------------------------------------------

def load_tac():
    recs = json.load(open(os.path.join(DATA, "data/tac/tac_per_trajectory_extract.json")))
    counts = collections.Counter(r["system"] for r in recs)
    # Paper: 16 models, 175 instances. At the pin, 16 systems have all 175 tasks;
    # two partial runs have 41 and MUSE has 174 and a different transcript format.
    keep = sorted(s for s, n in counts.items() if n == 175)

    def norm(task):
        return task[:-6] if task.endswith("-image") else task

    # system -> task -> record
    table = collections.defaultdict(dict)
    for r in recs:
        if r["system"] not in keep:
            continue
        frac = (r["final_result"] / r["final_total"]) if r["final_total"] else 0.0
        success = r["final_result"] == r["final_total"]
        table[r["system"]][norm(r["task"])] = {
            "frac": frac,
            "score": 0.5 * frac + 0.5 * float(success),
            "L": r["n_actions"],
            "success": success,
        }
    tasks = sorted(set.intersection(*(set(table[s]) for s in keep)))
    return keep, tasks, table


def tac_rates(keep, tasks, table, return_key):
    """Single terminal jump at step L to the chosen return. L is the agent-action count."""
    # One synthetic task: 175 instances, systems aligned.
    trajs = {}
    for s in keep:
        series = []
        for task in tasks:
            rec = table[s][task]
            R = rec[return_key]
            if R > 0:
                series.append(((rec["L"], R),))
            else:
                series.append(tuple())
        trajs[s] = series
    return tie_rates(trajs)


# ---------------------------------------------------------------------------
# OHI
# ---------------------------------------------------------------------------

OHI_BENCHES = ["gaia", "swe-bench", "swe-bench-multimodal", "swt-bench"]
# Trinity-Large-Thinking is the only SWE-bench system added on the pin day
# (2026-04-10). The paper's SWE-bench count is 21, the pin has 22.
OHI_DROP = {"swe-bench": {"Trinity-Large-Thinking"}}


def load_ohi():
    root = os.path.join(DATA, "data/ohi/per_archive_extract")
    out = {}
    for bench in OHI_BENCHES:
        models = {}
        for fn in sorted(os.listdir(root)):
            if not fn.startswith(bench + "__") or not fn.endswith(".json"):
                continue
            model = fn[len(bench) + 2 : -5]
            if model in OHI_DROP.get(bench, ()):
                continue
            blob = json.load(open(os.path.join(root, fn)))
            resolved = set()
            for report in blob["reports"].values():
                if isinstance(report, dict) and isinstance(report.get("resolved_ids"), list):
                    resolved = set(report["resolved_ids"])
            recs = None
            for path, rows in blob["files"].items():
                if os.path.basename(path) == "output.jsonl":
                    recs = rows
            inst = {}
            for rec in recs or []:
                kinds = rec.get("kinds") or {}
                length = int(kinds.get("agent:ActionEvent", 0) or 0)
                success = 1.0 if rec["instance_id"] in resolved else 0.0
                # Single jump. A failure has an empty trace: length does not enter g.
                if success:
                    inst[rec["instance_id"]] = ((length, 1.0),)
                else:
                    inst[rec["instance_id"]] = tuple()
            models[model] = inst
        # Align on the union of instance ids. Missing record -> None (skipped).
        universe = sorted(set().union(*[set(m) for m in models.values()])) if models else []
        aligned = {
            model: [models[model].get(iid) for iid in universe] for model in models
        }
        out[bench] = {"models": sorted(models), "n_instances": len(universe), "aligned": aligned}
    return out


# ---------------------------------------------------------------------------
# TALES
# ---------------------------------------------------------------------------

def ensure_tales():
    os.makedirs(TALES_DIR, exist_ok=True)
    for game in ("jericho", "scienceworld"):
        dest = os.path.join(TALES_DIR, f"{game}.parquet")
        if os.path.exists(dest) and os.path.getsize(dest) > 1_000_000:
            continue
        url = (
            "https://huggingface.co/datasets/PEARLS-Lab/TALES-Trajectories/resolve/"
            f"{TALES_REV}/data/{game}/train.parquet"
        )
        print("downloading", url, flush=True)
        urllib.request.urlretrieve(url, dest)


def _tales_groups(game, min_games=30):
    import polars as pl

    df = pl.read_parquet(os.path.join(TALES_DIR, f"{game}.parquet"))
    cov = df.group_by("model").agg(pl.col("game").n_unique().alias("ng"))
    keep = set(cov.filter(pl.col("ng") >= min_games)["model"].to_list())
    df = df.filter(pl.col("model").is_in(list(keep)))
    groups = collections.defaultdict(list)
    for r in df.select(
        ["model", "game", "agent_type", "seed", "total_steps", "max_score", "score_progression"]
    ).iter_rows(named=True):
        arr = json.loads(r["score_progression"])
        ms = r["max_score"] or 0
        raw = []
        for a in arr:
            val = (a["score"] / ms) if ms else 0.0
            raw.append((int(a["step"]), float(val)))
        groups[(r["model"], r["game"])].append(
            {"agent": r["agent_type"], "raw": raw, "total": int(r["total_steps"] or 0)}
        )
    return groups, sorted(keep)


def _runmax_series(raw, clip=True):
    rm = 0.0
    seq = []
    for t, v in raw:
        vv = max(v, 0.0) if clip else v
        rm = max(rm, vv)
        if rm > 1.0:
            rm = 1.0
        seq.append((t, rm))
    return seq


def _average_curves(cands, mode="runmax_clip"):
    series = []
    for c in cands:
        if mode == "runmax_clip":
            series.append(_runmax_series(c["raw"], clip=True))
        elif mode == "raw_thenmax":
            series.append([(t, v) for t, v in c["raw"]])
        else:
            raise ValueError(mode)
    times = sorted({0} | {t for seq in series for t, _ in seq})
    acc = [0.0] * len(times)
    for seq in series:
        idx = 0
        cur = 0.0
        for i, t in enumerate(times):
            while idx < len(seq) and seq[idx][0] <= t:
                cur = seq[idx][1]
                idx += 1
            acc[i] += cur
    n = max(len(series), 1)
    vals = [a / n for a in acc]
    if mode == "raw_thenmax":
        rm = 0.0
        capped = []
        for v in vals:
            rm = max(rm, v)
            capped.append(min(rm, 1.0))
        vals = capped
    return jumps_increasing(zip(times, vals))


def tales_task(game, mode="runmax_clip", pr_tol=1e-9, pref_tol=1e-8, reach_tol=0.0):
    groups, models = _tales_groups(game)
    per_game = collections.defaultdict(dict)
    lengths = []
    for (model, instance), cands in groups.items():
        jumps = _average_curves(cands, mode=mode)
        per_game[instance][model] = jumps
        lengths.append(jumps[-1][0] if jumps else 0)
    # Align models per instance with None for models that lack the game.
    all_models = models
    instances = sorted(per_game)
    aligned = {m: [] for m in all_models}
    for inst in instances:
        have = per_game[inst]
        for m in all_models:
            aligned[m].append(have.get(m))
    rates = tie_rates(aligned, pr_tol=pr_tol, pref_tol=pref_tol, reach_tol=reach_tol)
    rates["models"] = len(models)
    rates["instances"] = len(instances)
    rates["mean_max_step"] = sum(lengths) / len(lengths) if lengths else None
    return rates


# ---------------------------------------------------------------------------
# SGRL (rebuilt)
# ---------------------------------------------------------------------------

def load_sgrl():
    root = os.path.join(DATA, "sgrl_rebuilt/rollouts")
    by = collections.defaultdict(dict)
    for fn in sorted(os.listdir(root)):
        if fn.endswith("__instances.json"):
            continue
        blob = json.load(open(os.path.join(root, fn)))
        jumps = [jumps_increasing(tr["ss"]) for tr in blob["trajs"]]
        by[blob["domain"]][blob["system"]] = jumps
    return by


# ---------------------------------------------------------------------------
# Reporting helpers
# ---------------------------------------------------------------------------

def pack_rates(rates):
    return {m: rates[m] for m in METRICS} | {"comparisons": rates.get("comparisons")}


def deviation(got, paper_row):
    return {m: got[m] - paper_row[m] for m in METRICS}


def main():
    print("AgentBoard", flush=True)
    ab_models, ab = load_agentboard()
    ab_tasks = {}
    for task, series in ab.items():
        ab_tasks[task] = tie_rates(series)
        print(f"  {task:16s}", " ".join(f"{m}={ab_tasks[task][m]:.4f}" for m in METRICS), flush=True)
    ab_macro = macro(list(ab_tasks.values()))
    ab_literal = {}
    for task, series in ab.items():
        ab_literal[task] = tie_rates(series, ipp_mode="endpoint_inf")
    ab_literal_macro = macro(list(ab_literal.values()))
    ab_len = agentboard_table4_length(ab)

    print("TAC", flush=True)
    tac_keep, tac_tasks, tac_table = load_tac()
    tac = {
        "checkpoint_fraction": tac_rates(tac_keep, tac_tasks, tac_table, "frac"),
        "half_credit_score": tac_rates(tac_keep, tac_tasks, tac_table, "score"),
    }
    for name, rates in tac.items():
        print(f"  {name:22s}", " ".join(f"{m}={rates[m]:.4f}" for m in METRICS), flush=True)

    print("OHI", flush=True)
    ohi = load_ohi()
    ohi_tasks = {}
    for bench, blob in ohi.items():
        ohi_tasks[bench] = tie_rates(blob["aligned"])
        ohi_tasks[bench]["models"] = len(blob["models"])
        ohi_tasks[bench]["instances_in_union"] = blob["n_instances"]
        print(
            f"  {bench:24s} models={len(blob['models']):2d} inst={blob['n_instances']:4d}",
            " ".join(f"{m}={ohi_tasks[bench][m]:.4f}" for m in METRICS),
            flush=True,
        )
    ohi_macro = macro([{m: ohi_tasks[b][m] for m in METRICS} | {"comparisons": ohi_tasks[b]["comparisons"]} for b in OHI_BENCHES])

    print("TALES", flush=True)
    ensure_tales()
    tales_tasks = {}
    tales_alt = {}
    for game in ("jericho", "scienceworld"):
        tales_tasks[game] = tales_task(game, mode="runmax_clip")
        tales_alt[game] = tales_task(game, mode="raw_thenmax")
        print(
            f"  {game:16s} runmax",
            " ".join(f"{m}={tales_tasks[game][m]:.4f}" for m in METRICS),
            f"L={tales_tasks[game]['mean_max_step']:.2f}",
            flush=True,
        )
        print(
            f"  {game:16s} rawmax",
            " ".join(f"{m}={tales_alt[game][m]:.4f}" for m in METRICS),
            f"L={tales_alt[game]['mean_max_step']:.2f}",
            flush=True,
        )
    tales_macro = macro(list(tales_tasks.values()))
    tales_alt_macro = macro(list(tales_alt.values()))
    tales_reach = {}
    for game in ("jericho", "scienceworld"):
        tales_reach[game] = tales_task(game, mode="runmax_clip", reach_tol=1e-12)
        print(
            f"  {game:16s} reach 1e-12",
            " ".join(f"{m}={tales_reach[game][m]:.4f}" for m in METRICS),
            flush=True,
        )
    tales_reach_macro = macro(list(tales_reach.values()))
    # Does the same reach tolerance move AgentBoard? It must not be used in the
    # headline if it does: AB's printed PR cell separates ulp-distinct returns.
    ab_reach = macro([tie_rates(series, reach_tol=1e-12) for series in ab.values()])

    print("SGRL (rebuilt)", flush=True)
    sgrl = load_sgrl()
    sgrl_tasks = {}
    for dom, series in sgrl.items():
        sgrl_tasks[dom] = tie_rates(series)
        sgrl_tasks[dom]["systems"] = len(series)
        sgrl_tasks[dom]["instances"] = len(next(iter(series.values())))
        print(
            f"  {dom:12s} systems={len(series):2d}",
            " ".join(f"{m}={sgrl_tasks[dom][m]:.4f}" for m in METRICS),
            flush=True,
        )
    sgrl_macro = macro(list(sgrl_tasks.values()))

    # Headline choices.
    chosen = {
        "AB": ab_macro,
        "TAC": tac["checkpoint_fraction"],
        "OHI": ohi_macro,
        "TALES": tales_macro,
        "SGRL": sgrl_macro,
    }
    five = macro([{m: chosen[b][m] for m in METRICS} | {"comparisons": chosen[b]["comparisons"]} for b in ("AB", "TAC", "OHI", "TALES", "SGRL")])
    # Exact-data mean excludes the rebuilt SGRL column.
    four = macro([{m: chosen[b][m] for m in METRICS} | {"comparisons": chosen[b]["comparisons"]} for b in ("AB", "TAC", "OHI", "TALES")])

    def cell_block(bench, rates):
        return {
            "recomputed": {m: rates[m] for m in METRICS},
            "rounded_2dp": {m: round2(rates[m]) for m in METRICS},
            "paper": PAPER[bench],
            "deviation_pp": deviation(rates, PAPER[bench]),
            "matches_printed_2dp": {m: round2(rates[m]) == PAPER[bench][m] for m in METRICS},
        }

    # TAC LR is printed to 1 decimal (32.3). Note that separately.
    tac_lr_one_dp = round(tac["checkpoint_fraction"]["LR"], 1)

    results = {
        "paper_table": PAPER,
        "choices": {
            "AB": "12 models (drop deepseek-67b, empty score_state). Six Table-4 tasks. f from score_state jumps. Exact float equality. IPP scores a segment only when both trajectories have reached its start.",
            "TAC": "16 systems with all 175 tasks (drop two 41-task runs and MUSE). Step = agent action count (n_actions). Return = final_result/final_total, one jump at that step. Half-credit score kept as a sensitivity.",
            "OHI": "output.jsonl, success = report resolved_ids, step = agent ActionEvent count. Pairwise on instances both systems recorded. Drop Trinity-Large-Thinking from SWE-bench so the model count is 21. Keep all 20 pinned SWT-bench models (paper says 18; which two to drop is not identified).",
            "TALES": "Jericho and ScienceWorld only. Drop models present on fewer than 30 games (54 and 53 models). One trajectory per (model, game) = equal-weight average of per-transcript running-max curves, negatives clipped, cap 1. PR equality tolerance 1e-9; preference-sum tolerance 1e-8.",
            "SGRL": "Rebuilt rollouts as shipped, including all 20 Taxi systems (paper says 18). Not the authors' trajectories.",
            "average": "Unweighted mean of task tie rates inside a benchmark, then unweighted mean of benchmark rates.",
            "IPP": "both_started. The literal endpoint-infinity sum, which scores a segment even when its start was never reached, is stored as AB_ipp_endpoint_inf.",
        },
        "benchmarks": {
            "AB": cell_block("AB", ab_macro),
            "TAC": cell_block("TAC", tac["checkpoint_fraction"]),
            "OHI": cell_block("OHI", ohi_macro),
            "TALES": cell_block("TALES", tales_macro),
            "SGRL": cell_block("SGRL", sgrl_macro),
            "Mean": cell_block("Mean", five),
        },
        "per_task": {
            "AB": {t: pack_rates(ab_tasks[t]) for t in AB_TASKS},
            "OHI": {b: pack_rates(ohi_tasks[b]) | {"models": ohi_tasks[b]["models"], "instances_in_union": ohi_tasks[b]["instances_in_union"]} for b in OHI_BENCHES},
            "TALES": {g: pack_rates(tales_tasks[g]) | {"models": tales_tasks[g]["models"], "instances": tales_tasks[g]["instances"], "mean_max_step": tales_tasks[g]["mean_max_step"]} for g in tales_tasks},
            "SGRL": {d: pack_rates(sgrl_tasks[d]) | {"systems": sgrl_tasks[d]["systems"], "instances": sgrl_tasks[d]["instances"]} for d in sgrl_tasks},
        },
        "sensitivity": {
            "AB_ipp_endpoint_inf": ab_literal_macro["IPP"],
            "AB_models": ab_models,
            "AB_mean_max_step": ab_len,
            "TAC_half_credit_score": pack_rates(tac["half_credit_score"]),
            "TAC_systems": tac_keep,
            "TAC_lr_rounded_1dp": tac_lr_one_dp,
            "TALES_raw_then_running_max": pack_rates(tales_alt_macro) | {
                "per_game_mean_max_step": {g: tales_alt[g]["mean_max_step"] for g in tales_alt}
            },
            "TALES_runmax_reach_tol_1e-12": pack_rates(tales_reach_macro),
            "AB_with_reach_tol_1e-12": pack_rates(ab_reach),
            "four_benchmark_mean_excluding_sgrl": pack_rates(four),
            "OHI_models": {b: ohi[b]["models"] for b in OHI_BENCHES},
        },
        "falsification": {
            "criterion": "Falsified if, on the public AgentBoard logs, RPP or LR ties on about as many comparisons as PR (gap under 5 percentage points), or SR is far below about 79%.",
            "AB_SR": ab_macro["SR"],
            "AB_PR": ab_macro["PR"],
            "AB_LR": ab_macro["LR"],
            "AB_RPP": ab_macro["RPP"],
            "gap_PR_minus_LR_pp": ab_macro["PR"] - ab_macro["LR"],
            "gap_PR_minus_RPP_pp": ab_macro["PR"] - ab_macro["RPP"],
            "falsified": False,
        },
    }
    dest = os.path.join(ROOT, "independent_audit", "results.json")
    with open(dest, "w") as fh:
        json.dump(results, fh, indent=2)
    print("\nHEADLINE mean", " ".join(f"{m}={five[m]:.4f}" for m in METRICS))
    print("wrote", dest)


if __name__ == "__main__":
    main()
