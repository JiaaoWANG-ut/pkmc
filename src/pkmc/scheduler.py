"""Task scheduler - spawns parallel dimer jobs."""

import logging
import os
import re
import shutil
import subprocess
import sys

import psutil

from pkmc.config import PKMCConfig
from pkmc.utils.layers import find_max_LM

log = logging.getLogger(__name__)


def _count_running_workers():
    """Count running pkmc._worker processes."""
    count = 0
    for p in psutil.process_iter(attrs=['cmdline']):
        try:
            cmd = p.info['cmdline']
            if cmd and 'pkmc._worker' in ' '.join(cmd):
                count += 1
        except Exception:
            pass
    return count


def initialize_workspace(cfg: PKMCConfig):
    """Initialize saddle_search/LM_0 if it doesn't exist."""
    base = cfg.scheduler.saddle_search_dir
    lm0 = os.path.join(base, "LM_0")

    if os.path.isdir(lm0) and os.path.exists(os.path.join(lm0, "relaxed_is.xyz")):
        log.info("Workspace already initialized")
        return

    os.makedirs(lm0, exist_ok=True)
    src = "relaxed_is.xyz"
    if not os.path.exists(src):
        log.error("relaxed_is.xyz not found in current directory")
        return

    dst = os.path.join(lm0, "relaxed_is.xyz")
    shutil.copy(src, dst)
    log.info("Initialized %s", lm0)


def spawn_tasks(cfg: PKMCConfig, config_path="config.yaml"):
    """Spawn dimer tasks into free slots. Returns number spawned."""
    base = cfg.scheduler.saddle_search_dir
    max_lm = find_max_LM(base)

    if max_lm is None:
        initialize_workspace(cfg)
        max_lm = find_max_LM(base)
        if max_lm is None:
            return 0

    lm_dir = os.path.join(base, f"LM_{max_lm}")

    # Check if product.xyz exists (layer already promoted)
    if os.path.exists(os.path.join(lm_dir, "product.xyz")):
        log.info("product.xyz found in LM_%d, skipping spawn", max_lm)
        return 0

    src_relaxed = os.path.join(lm_dir, "relaxed_is.xyz")
    if not os.path.exists(src_relaxed):
        log.error("relaxed_is.xyz not found in %s", lm_dir)
        return 0

    running = _count_running_workers()
    free_slots = cfg.scheduler.max_parallel_task - running
    if free_slots <= 0:
        log.info("No free slots (running=%d, max=%d)", running, cfg.scheduler.max_parallel_task)
        return 0

    # Find max existing task ID
    existing = [int(n) for n in os.listdir(lm_dir) if re.fullmatch(r"\d+", n)]
    max_id = max(existing) if existing else -1

    spawned = 0
    task_dirs = []
    for task_id in range(max_id + 1, max_id + 1 + free_slots):
        task_dir = os.path.join(lm_dir, str(task_id))
        os.makedirs(task_dir, exist_ok=True)
        shutil.copy(src_relaxed, os.path.join(task_dir, "relaxed_is.xyz"))
        task_dirs.append(task_dir)
        spawned += 1

    if cfg.scheduler.inprocess:
        _run_inprocess(task_dirs, cfg)
    else:
        for task_dir in task_dirs:
            subprocess.Popen(
                [sys.executable, "-m", "pkmc._worker", "dimer",
                 "--workdir", task_dir, "--config", config_path],
                stdout=open(os.path.join(task_dir, "dimer_print.log"), "w"),
                stderr=subprocess.STDOUT,
            )

    log.info("Spawned %d tasks in LM_%d (IDs %d-%d)",
             spawned, max_lm, max_id + 1, max_id + spawned)
    return spawned


def _run_inprocess(task_dirs, cfg):
    """Run dimer tasks sequentially in-process, recreating calculator each time."""
    from pkmc.calculator import make_calculator
    from pkmc.dimer import run_dimer_search

    for task_dir in task_dirs:
        log.info("Running dimer in-process: %s", task_dir)
        try:
            try:
                import torch._dynamo
                torch._dynamo.reset()
            except Exception:
                pass
            calc = make_calculator(cfg.calculator)
            run_dimer_search(task_dir, cfg, calc=calc)
        except Exception as e:
            log.warning("Task failed %s: %s", task_dir, e)
