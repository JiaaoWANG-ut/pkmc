"""Transition state connectivity verification."""

import logging
import os

import numpy as np
from ase.io import read

from pkmc.utils.rmsd import rmsd_align

log = logging.getLogger(__name__)


def verify_connectivity(workdir):
    """Verify TS connectivity in workdir. Returns dict with results."""
    atoms_IS = read(os.path.join(workdir, "relaxed_is.xyz"))
    atoms_TS = read(os.path.join(workdir, "relaxed_ts.xyz"))
    atoms_fs1 = read(os.path.join(workdir, "relaxed_fs1.xyz"))
    atoms_fs2 = read(os.path.join(workdir, "relaxed_fs2.xyz"))

    diff = np.linalg.norm(atoms_fs1.positions - atoms_fs2.positions)
    geo_not_same = diff > 0.1

    rms_fs1 = rmsd_align(atoms_IS.positions, atoms_fs1.positions)
    rms_fs2 = rmsd_align(atoms_IS.positions, atoms_fs2.positions)
    connect_to_IS = (rms_fs1 < 0.1 or rms_fs2 < 0.1)

    good_TS = (geo_not_same and connect_to_IS)
    disconnect = True if (geo_not_same and not connect_to_IS) else None

    product_path = None
    if good_TS:
        if rms_fs1 > rms_fs2:
            product_path = os.path.abspath(os.path.join(workdir, "relaxed_fs1.xyz"))
        else:
            product_path = os.path.abspath(os.path.join(workdir, "relaxed_fs2.xyz"))

    # Write result.txt
    with open(os.path.join(workdir, "result.txt"), "w") as f:
        f.write("===== Transition State Verification =====\n")
        f.write(f"2P_GEO_NOT_SAME = {geo_not_same}\n")
        f.write(f"1P_GEO_CONNECT_TO_IS = {connect_to_IS}\n")
        f.write("------------------------------------------\n")
        f.write(f"GOOD_TS = {good_TS}\n")
        f.write(f"Disconnect = {disconnect}\n")
        f.write(f"PRODUCT = {product_path or 'None'}\n")

    # Append to result_energy.txt
    energy_file = os.path.join(workdir, "result_energy.txt")
    with open(energy_file, "a") as f:
        f.write("\n===== Connectivity Verification Summary =====\n")
        f.write(f"2P_GEO_NOT_SAME = {geo_not_same}\n")
        f.write(f"1P_GEO_CONNECT_TO_IS = {connect_to_IS}\n")
        f.write(f"GOOD_TS = {good_TS}\n")
        f.write(f"Disconnect = {disconnect}\n")
        f.write(f"PRODUCT = {product_path or 'None'}\n")

    log.info("Verification: GOOD_TS=%s workdir=%s", good_TS, workdir)
    return {
        "geo_not_same": geo_not_same,
        "connect_to_IS": connect_to_IS,
        "good_TS": good_TS,
        "product_path": product_path,
    }
