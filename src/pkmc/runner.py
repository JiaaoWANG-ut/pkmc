"""Auto-loop runner replacing auto.sh."""

import logging
import os
import signal
import time

from pkmc.config import load_config
from pkmc.scheduler import initialize_workspace, spawn_tasks
from pkmc.promotor import run_promotor

log = logging.getLogger(__name__)

_stop = False


def _handle_signal(signum, frame):
    global _stop
    _stop = True
    log.info("Received signal %d, stopping after current cycle", signum)


def run_loop(config_path="config.yaml"):
    """Main auto-loop: schedule + promote, repeat."""
    global _stop
    _stop = False

    lockfile = "pkmc.lock"
    if os.path.exists(lockfile):
        log.error("Lock file exists: %s (another instance running?)", lockfile)
        return 1

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    open(lockfile, "w").close()
    log.info("Lock acquired, starting PKMC loop")

    try:
        while not _stop:
            cfg = load_config(config_path)
            initialize_workspace(cfg)
            spawn_tasks(cfg, config_path)
            run_promotor(cfg, config_path)

            for _ in range(cfg.runner.loop_interval):
                if _stop:
                    break
                time.sleep(1)
    finally:
        os.remove(lockfile)
        log.info("Lock released, loop stopped")

    return 0
