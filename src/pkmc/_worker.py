"""Subprocess entry point for scheduler-spawned tasks."""

import argparse
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(name)s %(message)s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["dimer", "optimize", "validate"])
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--config", required=True)
    args = parser.parse_args()

    from pkmc.config import load_config
    cfg = load_config(args.config)

    if args.command == "dimer":
        from pkmc.dimer import run_dimer_search
        run_dimer_search(args.workdir, cfg)
    elif args.command == "optimize":
        from pkmc.optimize import relax_structure
        import os
        inp = os.path.join(args.workdir, "model.xyz")
        out = os.path.join(args.workdir, "relaxed_is.xyz")
        relax_structure(inp, out, cfg)
    elif args.command == "validate":
        from pkmc.validate import verify_connectivity
        verify_connectivity(args.workdir)


if __name__ == "__main__":
    main()
