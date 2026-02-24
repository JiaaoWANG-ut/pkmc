"""Bayesian batch confidence analysis for promotion mode 5."""

import logging
import math
import os

from pkmc.config import PKMCConfig

log = logging.getLogger(__name__)


def bayesian_batch_analysis(good_barriers, total_attempts, cfg: PKMCConfig):
    """Compute Bayesian batch confidence. Returns (confidence, e_min, pick_idx)."""
    bcfg = cfg.promotion.bayesian
    if not good_barriers:
        return 0.0, None, None

    e_min = min(good_barriers)
    m_all = len(good_barriers)
    n_near = sum(1 for b in good_barriers if b <= e_min + bcfg.delta_near)

    p_beat_base = bcfg.alpha / (bcfg.alpha + bcfg.beta + m_all)
    s_dup = math.exp(-bcfg.gamma_dup * max(0, n_near - 1))
    p_beat = p_beat_base * s_dup

    r = 1 if bcfg.r_mode == "one" else max(1, int(bcfg.r_mode))
    confidence = (1 - p_beat) ** r

    log.info("Bayesian: m=%d n_near=%d p_beat=%.4f conf=%.4f", m_all, n_near, p_beat, confidence)
    return confidence, e_min, None


def bayesian_select(rows, good_rows, cfg: PKMCConfig):
    """Mode 5: Bayesian-guided TS selection."""
    bcfg = cfg.promotion.bayesian
    good_barriers = [r["Barrier"] for r in good_rows if r["Barrier"] is not None]

    confidence, e_min, _ = bayesian_batch_analysis(good_barriers, len(rows), cfg)

    if confidence < bcfg.batch_confidence_threshold:
        log.info("Bayesian confidence %.4f < %.4f, skip", confidence, bcfg.batch_confidence_threshold)
        return None

    valid = [r for r in good_rows if r["Barrier"] is not None and r["Barrier"] >= bcfg.min_barrier_wall]
    if not valid:
        log.info("No good TS above min_barrier_wall")
        return None

    return min(valid, key=lambda r: r["Barrier"])
