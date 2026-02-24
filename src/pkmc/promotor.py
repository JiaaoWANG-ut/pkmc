"""Task promotor - validates and promotes transition states."""

import logging
import os
import random
import shutil
import subprocess

import numpy as np

from pkmc.config import PKMCConfig
from pkmc.utils.layers import find_max_LM, sorted_subdirs
from pkmc.utils.parsing import parse_result_energy

log = logging.getLogger(__name__)


def validate_layer(lm_dir, cfg: PKMCConfig, config_path="config.yaml"):
    """Run validation on all pending tasks in a layer."""
    import sys
    subdirs = sorted_subdirs(lm_dir)
    pending = []
    for name in subdirs:
        sub = os.path.join(lm_dir, name)
        if not os.path.exists(os.path.join(sub, "result.txt")):
            pending.append(sub)

    log.info("Validating %d/%d tasks in %s", len(pending), len(subdirs), lm_dir)

    for sub in pending:
        subprocess.Popen(
            [sys.executable, "-m", "pkmc._worker", "validate",
             "--workdir", sub, "--config", config_path],
            stdout=open(os.path.join(sub, "validate_log.txt"), "w"),
            stderr=subprocess.STDOUT,
        ).wait()

    log.info("Validation complete")


def collect_results(lm_dir, LMx):
    """Collect and return parsed results from all tasks in a layer."""
    rows = []
    for name in sorted(os.listdir(lm_dir), key=lambda x: (len(x), x)):
        fp = os.path.join(lm_dir, name, "result_energy.txt")
        if not os.path.isfile(fp):
            continue
        d = parse_result_energy(fp)
        d["Folder"] = f"LM_{LMx}/{name}"
        rows.append(d)
    return sorted(rows, key=lambda r: (r["Barrier"] if r["Barrier"] is not None else -1), reverse=True)


def select_ts(rows, cfg: PKMCConfig):
    """Select a TS for promotion based on promotion mode. Returns chosen row or None."""
    pcfg = cfg.promotion
    min_num = pcfg.min_saddle_search_num
    if len(rows) < min_num:
        log.info("Not enough saddles (%d < %d), skip promotion", len(rows), min_num)
        return None

    mode = pcfg.mode
    good_rows = [r for r in rows if r.get("GOOD_TS")
                 and r["Barrier"] is not None and r["Barrier"] > pcfg.saddle_min_energy]

    # Global confidence check (modes 0-4)
    if mode <= 4 and good_rows:
        lowest = min(r["Barrier"] for r in good_rows)
        same_low_num = sum(1 for r in good_rows
                          if abs(r["Barrier"] - lowest) < pcfg.confidence_window)
        confidence = 1 - 1 / (1 + same_low_num)
        log.info("Confidence=%.3f (threshold=%.3f)", confidence, pcfg.confidence_threshold)
        if confidence < pcfg.confidence_threshold:
            log.info("Confidence too low, skip promotion")
            return None

    if mode == 0:
        if not good_rows:
            return None
        return min(good_rows, key=lambda r: r["Barrier"])

    elif mode == 1:
        if not good_rows:
            return None
        k = 8.617333262e-5
        barriers = np.array([r["Barrier"] for r in good_rows])
        weights = np.exp(-barriers / (k * pcfg.temperature))
        probs = weights / weights.sum()
        return random.choices(good_rows, weights=probs, k=1)[0]

    elif mode == 2:
        if not good_rows:
            return None
        lowest = min(r["Barrier"] for r in good_rows)
        near = [r for r in good_rows if abs(r["Barrier"] - lowest) < pcfg.confidence_window]
        return random.choice(near)

    elif mode == 3:
        return random.choice(rows) if rows else None

    elif mode == 4:
        high = [r for r in rows if r["Barrier"] and r["Barrier"] > pcfg.high_barrier_min]
        return random.choice(high) if high else None

    elif mode == 5:
        from pkmc.bayesian import bayesian_select
        return bayesian_select(rows, good_rows, cfg)

    log.error("Invalid promotion_mode = %d", mode)
    return None


def promote(lm_dir, LMx, chosen, base="saddle_search"):
    """Copy product to next layer."""
    product = chosen["ProductPath"]
    if not product or not os.path.exists(product):
        log.error("Product not found, cannot promote")
        return False

    next_LM = os.path.join(base, f"LM_{LMx + 1}")
    os.makedirs(next_LM, exist_ok=True)
    shutil.copy(product, os.path.join(next_LM, "relaxed_is.xyz"))

    # Archive chosen TS info in current layer
    folder = chosen["Folder"].split("/")[-1]
    chosen_dir = os.path.join(lm_dir, folder)
    shutil.copy(product, os.path.join(lm_dir, os.path.basename(product)))
    shutil.copy(os.path.join(chosen_dir, "relaxed_ts.xyz"),
                os.path.join(lm_dir, f"relaxed_ts_{folder}.xyz"))
    shutil.copy(os.path.join(chosen_dir, "result_energy.txt"),
                os.path.join(lm_dir, f"result_energy_{folder}.txt"))

    log.info("Promoted LM_%d -> LM_%d (TS from %s)", LMx, LMx + 1, chosen["Folder"])
    return True


def run_promotor(cfg: PKMCConfig, config_path="config.yaml"):
    """Full promotor pipeline: validate, collect, select, promote."""
    base = cfg.scheduler.saddle_search_dir
    LMx = find_max_LM(base)
    if LMx is None:
        log.info("No LM layers found")
        return

    lm_dir = os.path.join(base, f"LM_{LMx}")
    log.info("Processing layer LM_%d", LMx)

    validate_layer(lm_dir, cfg, config_path)
    rows = collect_results(lm_dir, LMx)
    if not rows:
        log.info("No results found")
        return

    chosen = select_ts(rows, cfg)
    if chosen is None:
        return

    log.info("Selected TS: %s (barrier=%.4f)", chosen["Folder"], chosen.get("Barrier", 0))
    promote(lm_dir, LMx, chosen, base)
