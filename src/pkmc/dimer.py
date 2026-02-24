"""Dimer saddle point search."""

import logging
import time
import random

import numpy as np
from ase.io import read, write
from ase.optimize import FIRE
from ase.mep.dimer import DimerControl, MinModeAtoms, MinModeTranslate

from pkmc.calculator import make_calculator
from pkmc.config import PKMCConfig

log = logging.getLogger(__name__)


def _setup_displacement(control, atoms, cfg_disp):
    """Configure dimer displacement from config."""
    method = cfg_disp.method

    if method == "vector":
        control.set_parameter("displacement_method", "vector")
        return

    # gauss or mask-based
    control.set_parameter("displacement_method", "gauss")
    control.set_parameter("gauss_std", cfg_disp.gauss_std)

    if cfg_disp.center_indices is not None:
        # Explicit mask mode
        mask = [False] * len(atoms)
        for i in cfg_disp.center_indices:
            mask[i] = True
        control.set_parameter("mask", mask)
    elif cfg_disp.center_element:
        # Random atom of given element + neighbors
        candidates = [i for i, a in enumerate(atoms) if a.symbol == cfg_disp.center_element]
        if not candidates:
            candidates = list(range(len(atoms)))
        control.set_parameter("displacement_center", random.choice(candidates))
        control.set_parameter("number_of_displacement_atoms", cfg_disp.number_of_atoms)
    else:
        control.set_parameter("displacement_center", random.choice(range(len(atoms))))
        control.set_parameter("number_of_displacement_atoms", cfg_disp.number_of_atoms)


def run_dimer_search(workdir, cfg: PKMCConfig, calc=None):
    """Run a dimer saddle point search in workdir.

    Args:
        calc: optional pre-built ASE calculator (avoids reloading GPU models).

    Returns dict with energy results, or None on failure.
    """
    import os
    _calc = calc or make_calculator(cfg.calculator)
    is_path = os.path.join(workdir, "relaxed_is.xyz")
    atoms = read(is_path)
    atoms.calc = _calc

    E_min = atoms.get_potential_energy()
    log.info("E_IS = %.6f eV", E_min)

    with open(os.path.join(workdir, "IS_energy.txt"), "w") as f:
        f.write(f"E_IS = {E_min:.10f}\n")

    # Configure dimer
    dc = cfg.dimer
    control = DimerControl(
        dimer_separation=dc.separation,
        max_num_rot=dc.max_num_rot,
        f_rot_min=dc.f_rot_min,
        order=dc.order,
        maximum_translation=dc.maximum_translation,
    )
    _setup_displacement(control, atoms, dc.displacement)

    mm_atoms = MinModeAtoms(atoms, control=control)
    mm_atoms.displace()
    log.info("Dimer initialized with random displacement")

    translator = MinModeTranslate(
        mm_atoms,
        trajectory=os.path.join(workdir, "dimer_TS.traj"),
        logfile=os.path.join(workdir, "dimer.log"),
    )

    t0 = time.time()
    try:
        for _ in translator.irun(fmax=dc.fmax):
            pass
    except Exception as e:
        elapsed = time.time() - t0
        log.warning("Dimer search failed in %s: %s", workdir, e)
        with open(os.path.join(workdir, "FAILED"), "w") as f:
            f.write(str(e) + "\n")
        return None
    elapsed = time.time() - t0

    # Extract TS
    TS_atoms = mm_atoms.atoms.copy()
    TS_atoms.calc = _calc
    E_TS = TS_atoms.get_potential_energy()
    write(os.path.join(workdir, "relaxed_ts.xyz"), TS_atoms)
    log.info("Found TS: E_TS = %.6f eV", E_TS)

    # Generate FS1/FS2 along lowest curvature mode
    mode = np.array(mm_atoms.get_eigenmode())
    mode /= np.linalg.norm(mode)
    amp = 0.1

    atoms_plus = TS_atoms.copy()
    atoms_minus = TS_atoms.copy()
    atoms_plus.positions += amp * mode
    atoms_minus.positions -= amp * mode

    # Relax FS1/FS2
    for tag, a in [("fs1", atoms_plus), ("fs2", atoms_minus)]:
        a.calc = _calc
        opt = FIRE(a, logfile=os.path.join(workdir, f"relax_{tag}.log"))
        opt.run(fmax=dc.fmax_relax)
        write(os.path.join(workdir, f"relaxed_{tag}.xyz"), a)

    E_fs1 = atoms_plus.get_potential_energy()
    E_fs2 = atoms_minus.get_potential_energy()

    # Write results
    rel_TS = E_TS - E_min
    result = {
        "E_IS": E_min, "E_TS": E_TS, "E_FS1": E_fs1, "E_FS2": E_fs2,
        "Barrier": rel_TS, "elapsed": elapsed,
    }

    with open(os.path.join(workdir, "result_energy.txt"), "w") as f:
        f.write("===== Dimer Energy Results =====\n")
        f.write(f"E_IS_Absolute = {E_min:.6f}\n")
        f.write(f"E_TS_Absolute = {E_TS:.6f}\n")
        f.write(f"E_FS1_Absolute = {E_fs1:.6f}\n")
        f.write(f"E_FS2_Absolute = {E_fs2:.6f}\n")
        f.write(f"E_TS_Relative_to_IS = {rel_TS:.6f}\n")
        f.write(f"E_FS1_Relative_to_IS = {E_fs1 - E_min:.6f}\n")
        f.write(f"E_FS2_Relative_to_IS = {E_fs2 - E_min:.6f}\n")
        f.write(f"Barrier_TS-IS = {rel_TS:.6f}\n")
        f.write(f"Elapsed_time = {elapsed:.2f}\n")

    log.info("Dimer search complete in %.1fs", elapsed)
    return result
