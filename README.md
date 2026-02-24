# PKMC — Probabilistic Kinetic Monte Carlo

Automated saddle point searching/ reaction network searching framework based on the Dimer method for probabilistic kinetic Monte Carlo simulations.

## Features

- **Automatic saddle point validation** — Each transition state is automatically verified for connectivity: PKMC checks that FS1 and FS2 are geometrically distinct and that one connects back to the initial state, labeling each result as `GOOD_TS` or `BAD_TS` without manual inspection.

- **Customizable reaction region of interest** — Users define which atoms participate in the dimer displacement, focusing the saddle point search on physically meaningful reaction coordinates. This is controlled via the `displacement` section in `config.yaml`:

  **Surface catalysis** — restrict search to adsorbed molecules only:
  ```yaml
  displacement:
    method: mask
    center_indices: [73, 74, 75, 76, 77, 78, 79, 80, 81]  # ethanol molecule indices
  ```

  **Layered materials / layer sliding** — select one layer (e.g., top layer of BN):
  ```yaml
  displacement:
    method: mask
    center_indices: [0, 1, 2, 3, 4, 5, 6, 7, 8]  # top BN layer
  ```

  **Interlayer bonding / single-atom migration** — target a specific atom:
  ```yaml
  displacement:
    method: mask
    center_indices: [42]  # single bridging atom between layers
  ```

  **Battery ion transport** — define a migrating ion set by element:
  ```yaml
  displacement:
    method: gauss
    gauss_std: 0.3
    number_of_atoms: 3
    center_element: Li    # alkali ion: Li, Na, K, etc.
  ```
  This randomly picks one Li (or Na, K, Mg, Ca, ...) atom per dimer search as the displacement center, naturally sampling all possible migration paths across the structure.

- **Multiple promotion strategies** — Six promotion modes (0–5), each suited to different research goals:
  - **Mode 0 (Lowest Barrier)** — Always follows the minimum-energy pathway. Ideal for rapidly tracing decomposition routes of molecules on surfaces or finding the kinetically most favorable migration channel.
  - **Mode 1 (Boltzmann)** — Temperature-weighted stochastic selection. Enables accelerated dynamics for rare-event sampling, reproducing physically realistic transition rates for long-timescale simulations (e.g., solid-state ion diffusion over hours/days).
  - **Mode 2 (Confidence Window)** — Exhaustively samples the low-barrier region until statistically confident the true minimum has been found. Best for complex molecules on surfaces where thorough TS enumeration is needed before committing to a pathway.
  - **Mode 3 (Random)** — Uniformly explores the full TS landscape including high-barrier channels. Useful for systematic saddle point harvesting to augment ML force field (MLFF) training datasets where transition-state sampling is underrepresented.
  - **Mode 4 (High Barrier)** — Deliberately selects high-energy pathways. Complements Mode 0/1 by probing rare, high-barrier events that foundation models typically miss in their training data.
  - **Mode 5 (Bayesian)** — Bayesian batch confidence analysis with duplication penalty. Provides a principled stopping criterion for large-scale screening campaigns.

  Combined with randomized molecular rotation and displacement, these modes enable comprehensive TS-space sampling for surface catalysis, complex battery migration systems, and porous-material adsorption — systematically addressing the saddle-point undersampling problem in current MLFF foundation model datasets.

- **Pluggable calculators** — Supports NEP, EMT, FAIRChem UMA, Morse, and user-defined custom calculators via a unified factory interface.

- **Hot-reloadable configuration** — `config.yaml` is re-read every cycle, allowing parameter tuning (promotion mode, parallel task count, thresholds) without restarting.

## Installation

```bash
pip install -e .
```

Dependencies: numpy, scipy, matplotlib, psutil, pyyaml, ase

Optional dependencies (by calculator type):
- NEP: `pip install calorine`
- FAIRChem UMA: `pip install fairchem-core`

## Quick Start

```bash
# 1. Prepare working directory
mkdir my_project && cd my_project
cp /path/to/relaxed_is.xyz .
cp /path/to/config.yaml .
cp /path/to/nep.txt .          # NEP model file (if using NEP)

# 2. Initialize
pkmc init --structure relaxed_is.xyz

# 3. Auto-run (loop: schedule + promote)
pkmc run

# Or run steps manually:
pkmc schedule                   # Spawn a batch of dimer tasks
pkmc promote                    # Validate and promote
pkmc landscape                  # Generate reaction pathway plot
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `pkmc init --structure <file>` | Initialize workspace, create `saddle_search/LM_0/` |
| `pkmc run` | Auto-loop (schedule → promote → sleep → repeat) |
| `pkmc schedule` | Single scheduling pass, spawn parallel dimer tasks |
| `pkmc promote` | Single promotion pass, validate and select best TS |
| `pkmc landscape` | Generate reaction pathway CSV and energy plot |
| `pkmc optimize --input <file>` | Relax a structure |
| `pkmc convert --input <file>` | Convert structure format (any ASE format → extxyz) |

Global options:
- `--config config.yaml` (default)
- `-v` / `--verbose` (verbose logging, place before subcommand: `pkmc -v schedule`)

## Workflow

```
pkmc init
    │
    ▼
┌─────────────────────────────┐
│  pkmc schedule              │  Spawn N parallel dimer tasks
│  saddle_search/LM_x/0..N/  │  Each task searches for saddle points
└──────────┬──────────────────┘
           │ After tasks complete
           ▼
┌─────────────────────────────┐
│  pkmc promote               │  Validate TS connectivity
│  Select best TS → product   │  Promote to LM_{x+1}
└──────────┬──────────────────┘
           │
           ▼
      Repeat until done
           │
           ▼
┌─────────────────────────────┐
│  pkmc landscape             │  Generate pathway.png
│  reaction_pathway.csv       │  + CSV data
└─────────────────────────────┘
```

`pkmc run` automatically loops schedule → promote, with interval controlled by `runner.loop_interval`.

## Directory Structure

Layer-based directory layout generated during runtime:

```
saddle_search/
├── LM_0/                      # Layer 0 (initial structure)
│   ├── relaxed_is.xyz         # Initial state structure
│   ├── 0/                     # Task slot 0
│   │   ├── relaxed_is.xyz     # Input (copied from layer dir)
│   │   ├── relaxed_ts.xyz     # Transition state structure
│   │   ├── relaxed_fs1.xyz    # Final state 1
│   │   ├── relaxed_fs2.xyz    # Final state 2
│   │   ├── result_energy.txt  # Energy summary
│   │   ├── result.txt         # Connectivity validation result
│   │   ├── dimer_TS.traj      # Dimer trajectory
│   │   └── FAILED             # Failure marker (only if failed)
│   ├── 1/, 2/, ...            # More parallel task slots
│   ├── product.xyz            # Promoted product structure
│   ├── relaxed_ts_0.xyz       # Archived: selected TS
│   └── result_energy_0.txt    # Archived: selected energy result
├── LM_1/                      # Layer 1 (product from LM_0 as new IS)
│   └── ...
└── LM_2/, ...
```

## Configuration

All parameters are controlled via `config.yaml`, which is re-read every cycle and can be modified at any time. See `config.example.yaml` for a complete example.

### calculator — Potential Energy Surface

```yaml
calculator:
  type: nep                    # nep | emt | fairchem | morse | custom
  model_path: ./nep.txt        # NEP model path (type=nep only)
  params: {}                   # Extra parameters
```

Supported calculator types:

| Type | Description | Extra Dependency |
|------|-------------|------------------|
| `nep` | NEP machine learning potential (via calorine) | `calorine` |
| `emt` | EMT empirical potential (ASE built-in, FCC metals only) | none |
| `fairchem` | FAIRChem UMA universal ML potential | `fairchem-core` |
| `morse` | Morse potential (testing only) | `tsase` |
| `custom` | User-defined calculator (dynamic import) | user-defined |

FAIRChem configuration example:

```yaml
calculator:
  type: fairchem
  params:
    model: uma-s-1             # uma-s-1 | uma-s-1p1 | uma-m-1p1
    task: omat                 # omat | omol | oc20 | odac | omc
    device: null               # null=auto | cuda | cpu
```

Custom calculator example:

```yaml
calculator:
  type: custom
  params:
    module: my_package.calc
    class: MyCalculator
    arg1: value1
```

### dimer — Dimer Search Parameters

```yaml
dimer:
  separation: 0.001            # Dimer separation distance (Å)
  max_num_rot: 10              # Max rotations per step
  f_rot_min: 0.02              # Min rotation force (eV/Å)
  order: 1                     # Eigenmode order
  maximum_translation: 0.1     # Max translation per step (Å)
  fmax: 0.05                   # Dimer convergence threshold (eV/Å)
  fmax_relax: 0.01             # FS relaxation convergence (eV/Å)
  displacement:
    method: gauss              # gauss | vector | mask
    gauss_std: 0.3             # Gaussian displacement std dev
    number_of_atoms: 3         # Number of atoms to displace
    center_element: Li         # Center element for displacement (optional)
    center_indices: null       # Explicit atom indices (mask mode)
```

Displacement methods:
- `gauss` — Randomly select a `center_element` atom as center, apply Gaussian random displacement to `number_of_atoms` nearest atoms
- `vector` — Displace along a specified direction
- `mask` — Explicitly specify atoms to displace via `center_indices`

### scheduler — Task Scheduling

```yaml
scheduler:
  max_parallel_task: 25        # Max parallel tasks
  saddle_search_dir: saddle_search  # Root working directory
  inprocess: false             # true = sequential in-process execution (debug)
```

When `inprocess: true`, tasks run sequentially in the current process, useful for debugging or GPU model sharing. Default mode spawns independent subprocesses.

### promotion — Promotion Strategy

```yaml
promotion:
  mode: 0                      # Promotion mode (0-5)
  min_saddle_search_num: 20    # Min completed tasks before promotion
  saddle_min_energy: 0.1       # Min barrier threshold (eV), filters noise
  confidence_threshold: 0.8    # Confidence threshold (mode 0-4)
  confidence_window: 0.1       # Energy window (eV) for confidence calc
  temperature: 300             # Temperature (K), mode 1 only
  high_barrier_min: 0.5        # High barrier floor (eV), mode 4 only
```

Promotion modes:

| Mode | Name | Logic |
|------|------|-------|
| 0 | Lowest Barrier | Select GOOD_TS with minimum barrier |
| 1 | Boltzmann | Weighted random by exp(-barrier/kT) from GOOD_TS |
| 2 | Confidence Window | Random from barriers within ± confidence_window of lowest |
| 3 | Random | Random from all results (including BAD_TS) |
| 4 | High Barrier | Random from barriers > high_barrier_min |
| 5 | Bayesian | Bayesian batch confidence analysis |

Modes 0-4 perform an additional confidence check: `confidence = 1 - 1/(1 + same_low_num)`, skipping promotion if below threshold.

Bayesian mode (mode 5) additional configuration:

```yaml
promotion:
  mode: 5
  bayesian:
    alpha: 0.5                 # Beta distribution alpha
    beta: 0.5                  # Beta distribution beta
    r_mode: one                # Repeat mode
    batch_confidence_threshold: 0.90
    min_barrier_wall: 0.10     # Min barrier filter (eV)
    delta_near: 0.2            # "Near" energy window (eV)
    gamma_dup: 0.7             # Duplication penalty factor
```

### runner — Auto-Loop

```yaml
runner:
  loop_interval: 10            # Loop interval (seconds)
```

## Package Structure

```
src/pkmc/
├── __init__.py          # Exceptions (PKMCError, ConfigError, CalculatorError, ValidationError)
├── __main__.py          # python -m pkmc entry point
├── cli.py               # argparse subcommand dispatch
├── config.py            # PKMCConfig dataclass + load_config()
├── calculator.py        # make_calculator() factory
├── dimer.py             # run_dimer_search() — Dimer saddle point search
├── optimize.py          # relax_structure() — FIRE structure relaxation
├── validate.py          # verify_connectivity() — TS connectivity check
├── scheduler.py         # initialize_workspace() + spawn_tasks()
├── promotor.py          # validate_layer/collect_results/select_ts/promote
├── bayesian.py          # bayesian_batch_analysis() — Mode 5
├── landscape.py         # extract_pathway() + plot — Reaction pathway visualization
├── runner.py            # run_loop() — Auto-loop (lockfile + signal handling)
├── _worker.py           # Subprocess entry point (spawned by scheduler)
├── calculators/
│   └── morse.py         # Morse potential ASE Calculator
└── utils/
    ├── parsing.py       # parse_result_energy() — Parse result_energy.txt
    ├── rmsd.py          # rmsd_align() — Kabsch alignment algorithm
    ├── layers.py        # find_max_LM() + sorted_subdirs()
    └── convert.py       # any2xyz() — Format conversion
```

## Tests

```bash
python -m pytest tests/ -v
```

Coverage: config loading, result parsing, RMSD alignment, layer directory ops, promotion mode selection, Bayesian confidence.

## Examples

### LTA Zeolite Li-ion Diffusion (NEP)

```bash
cd examples/test-LTA
pkmc init --structure relaxed_is.xyz
pkmc run
```

### Cu(111) Surface Adatom Diffusion (EMT)

```bash
cd examples/test-Cu-adatom
pkmc init --structure relaxed_is.xyz
pkmc run
```

## result_energy.txt Format

Generated after each task completes, containing the following fields:

```
===== Dimer Energy Results =====
E_IS_Absolute = -95.497117
E_TS_Absolute = -94.152036
E_FS1_Absolute = -95.497094
E_FS2_Absolute = -95.492680
E_TS_Relative_to_IS = 1.345081
E_FS1_Relative_to_IS = 0.000024
E_FS2_Relative_to_IS = 0.004437
Barrier_TS-IS = 1.345081
Elapsed_time = 36.46
===== Connectivity Check =====
GEO_NOT_SAME = True
CONNECT_TO_IS = True
GOOD_TS = True
ProductPath = relaxed_fs2.xyz
```

- `GOOD_TS = True` means the TS is valid (FS1/FS2 differ and one connects back to IS)
- `ProductPath` points to the final state structure that differs from IS (i.e., the product)

## Citation

If you use PKMC in your research, please cite this repository.

## Author

[Jiaao Wang](https://scholar.google.com/citations?user=dY7r5TcAAAAJ&hl=en), [Henkelman Group](https://henkelman.cm.utexas.edu/) @ University of Texas at Austin


## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.


