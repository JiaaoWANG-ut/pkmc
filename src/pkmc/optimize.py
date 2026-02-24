"""Structure relaxation."""

import logging
import os

from ase.io import read, write
from ase.optimize import FIRE

from pkmc.calculator import make_calculator
from pkmc.config import PKMCConfig

log = logging.getLogger(__name__)


def relax_structure(input_path, output_path, cfg: PKMCConfig):
    """Relax a structure and return the final energy."""
    atoms = read(input_path)
    atoms.calc = make_calculator(cfg.calculator)

    log.info("Relaxing structure from %s", input_path)
    opt = FIRE(atoms, logfile=os.path.splitext(output_path)[0] + ".log")
    opt.run(fmax=cfg.dimer.fmax_relax)

    energy = atoms.get_potential_energy()
    write(output_path, atoms)

    energy_file = os.path.join(os.path.dirname(output_path), "IS_energy.txt")
    with open(energy_file, "w") as f:
        f.write(f"E_IS = {energy:.6f}\n")

    log.info("Relaxed: E = %.6f eV -> %s", energy, output_path)
    return energy
