"""CLI entry point for PKMC."""

import argparse
import logging
import sys

from pkmc import PKMCError


def cmd_run(args):
    from pkmc.runner import run_loop
    return run_loop(args.config)


def cmd_schedule(args):
    from pkmc.config import load_config
    from pkmc.scheduler import initialize_workspace, spawn_tasks
    cfg = load_config(args.config)
    initialize_workspace(cfg)
    n = spawn_tasks(cfg, args.config)
    print(f"Spawned {n} tasks")


def cmd_promote(args):
    from pkmc.config import load_config
    from pkmc.promotor import run_promotor
    cfg = load_config(args.config)
    run_promotor(cfg, args.config)


def cmd_landscape(args):
    from pkmc.config import load_config
    from pkmc.landscape import run_landscape
    cfg = load_config(args.config)
    run_landscape(cfg.scheduler.saddle_search_dir)


def cmd_optimize(args):
    from pkmc.config import load_config
    from pkmc.optimize import relax_structure
    cfg = load_config(args.config)
    relax_structure(args.input, args.output, cfg)


def cmd_convert(args):
    from pkmc.utils.convert import any2xyz
    any2xyz(args.input, args.output)
    print(f"Converted -> {args.output}")


def cmd_init(args):
    import shutil, os
    from pkmc.config import load_config
    cfg = load_config(args.config)
    base = cfg.scheduler.saddle_search_dir
    lm0 = os.path.join(base, "LM_0")
    os.makedirs(lm0, exist_ok=True)
    shutil.copy(args.structure, os.path.join(lm0, "relaxed_is.xyz"))
    print(f"Initialized {lm0}")


def main():
    parser = argparse.ArgumentParser(prog="pkmc", description="PKMC - Parallel Kinetic Monte Carlo")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command")

    # run
    p = sub.add_parser("run", help="Auto-loop (schedule + promote)")
    p.add_argument("--config", default="config.yaml")

    # schedule
    p = sub.add_parser("schedule", help="Single scheduling pass")
    p.add_argument("--config", default="config.yaml")

    # promote
    p = sub.add_parser("promote", help="Single promotion pass")
    p.add_argument("--config", default="config.yaml")

    # landscape
    p = sub.add_parser("landscape", help="Generate reaction pathway")
    p.add_argument("--config", default="config.yaml")

    # optimize
    p = sub.add_parser("optimize", help="Relax a structure")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--input", required=True)
    p.add_argument("--output", default="relaxed_is.xyz")

    # convert
    p = sub.add_parser("convert", help="Convert structure format")
    p.add_argument("--input", required=True)
    p.add_argument("--output", default="model.xyz")

    # init
    p = sub.add_parser("init", help="Initialize workspace")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--structure", required=True)

    args = parser.parse_args()

    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=level, format="%(name)s: %(message)s")

    if not args.command:
        parser.print_help()
        return 1

    dispatch = {
        "run": cmd_run, "schedule": cmd_schedule,
        "promote": cmd_promote, "landscape": cmd_landscape,
        "optimize": cmd_optimize, "convert": cmd_convert,
        "init": cmd_init,
    }

    try:
        return dispatch[args.command](args) or 0
    except PKMCError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
