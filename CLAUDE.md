# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

- **Install:** `pip install -e .`
- **Run tests:** `python -m pytest tests/ -v`
- **Run full workflow:** `python -m pkmc run`
- **Run scheduler only:** `python -m pkmc schedule`
- **Run promotor only:** `python -m pkmc promote`
- **Visualize pathway:** `python -m pkmc landscape`
- **CLI help:** `python -m pkmc --help`

Dependencies: `numpy scipy matplotlib psutil pyyaml ase`

## Architecture

PKMC is a Parallel Kinetic Monte Carlo framework for automated saddle point searching, packaged as `src/pkmc/`.

**Package structure:**
```
src/pkmc/
  __init__.py        # PKMCError exception hierarchy + __version__
  __main__.py        # python -m pkmc entry
  cli.py             # argparse subcommands
  config.py          # PKMCConfig dataclass + load_config()
  calculator.py      # make_calculator() factory (morse/nep/custom)
  dimer.py           # run_dimer_search(workdir, cfg)
  optimize.py        # relax_structure(input, output, cfg)
  validate.py        # verify_connectivity(workdir)
  scheduler.py       # initialize_workspace() + spawn_tasks()
  promotor.py        # validate/collect/select/promote pipeline
  bayesian.py        # Bayesian batch confidence (mode 5)
  landscape.py       # reaction pathway extraction + plotting
  runner.py          # auto-loop (replaces auto.sh)
  _worker.py         # subprocess entry for scheduler-spawned tasks
  calculators/
    morse.py         # Morse potential wrapper
  utils/
    parsing.py       # parse_result_energy() unified parser
    rmsd.py          # rmsd_align() Kabsch algorithm
    layers.py        # find_max_LM() + layer helpers
    convert.py       # any2xyz conversion
```

**Core workflow:**
1. `scheduler.py` — spawns parallel dimer jobs via `python -m pkmc._worker dimer` into `LM_x/{slot}/`
2. `promotor.py` — validates tasks, selects best TS (modes 0-5), promotes to next layer
3. `landscape.py` — builds reaction profile, outputs CSV + plot

**Configuration** (`config.yaml`, nested schema — see `config.example.yaml`):
- `calculator`: type (morse/nep/custom), model_path, params
- `dimer`: separation, rotation, displacement settings
- `scheduler`: max_parallel_task, saddle_search_dir
- `promotion`: mode (0-5), thresholds, bayesian sub-config
- `runner`: loop_interval
