"""Reaction pathway extraction and plotting."""

import logging
import os

import numpy as np
from scipy.interpolate import PchipInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pkmc.utils.parsing import parse_result_energy

log = logging.getLogger(__name__)


def _parse_energy_file(fp):
    """Parse a result_energy file for landscape purposes."""
    d = parse_result_energy(fp)
    return {
        "E_IS": d["E_IS"],
        "E_TS": d["TS"],
        "E_FS1": d["FS1"],
        "E_FS2": d["FS2"],
        "PRODUCT": d["ProductPath"],
    }


def _extract_energy_for_layer(lm_dir):
    """Extract (E_IS, E_TS, E_FS) for a promoted layer."""
    entries = os.listdir(lm_dir)
    result_files = [f for f in entries if f.startswith("result_energy_")]
    if not result_files:
        return None

    data = _parse_energy_file(os.path.join(lm_dir, result_files[0]))
    E_FS = None
    product = data["PRODUCT"]
    if product and "fs1" in product.lower():
        E_FS = data["E_FS1"]
    elif product and "fs2" in product.lower():
        E_FS = data["E_FS2"]

    return (data["E_IS"], data["E_TS"], E_FS)


def build_reaction_profile(energy_pathway):
    """Build continuous IS-TS-FS energy profile from layer data."""
    energies, labels = [], []
    for i, (lm_idx, E_IS, E_TS, E_FS) in enumerate(energy_pathway):
        if i == 0:
            energies.append(E_IS)
            labels.append(f"IS_{lm_idx}")
        else:
            energies.append(E_TS)
            labels.append(f"TS_{lm_idx}")
            energies.append(E_FS)
            labels.append(f"FS_{lm_idx}")
    return energies, labels


def extract_pathway(base="saddle_search"):
    """Scan all LM layers and extract energy pathway data."""
    if not os.path.exists(base):
        log.error("No %s/ found", base)
        return []

    lm_layers = sorted(
        [d for d in os.listdir(base) if d.startswith("LM_")],
        key=lambda x: int(x.split("_")[1])
    )

    pathway = []
    for lm in lm_layers:
        idx = int(lm.split("_")[1])
        lm_dir = os.path.join(base, lm)

        if idx == 0:
            # LM_0: only IS energy from any sub-task
            for sub in os.listdir(lm_dir):
                fp = os.path.join(lm_dir, sub, "result_energy.txt")
                if os.path.exists(fp):
                    data = _parse_energy_file(fp)
                    pathway.append((idx, data["E_IS"], None, None))
                    break
            else:
                pathway.append((idx, None, None, None))
            continue

        res = _extract_energy_for_layer(lm_dir)
        if res:
            pathway.append((idx, *res))
        else:
            pathway.append((idx, None, None, None))

    return pathway


def save_csv(pathway, output="reaction_pathway.csv"):
    """Save pathway data to CSV."""
    with open(output, "w") as f:
        f.write("Layer,E_IS,E_TS,E_FS\n")
        for (idx, E_IS, E_TS, E_FS) in pathway:
            f.write(f"{idx},{E_IS},{E_TS},{E_FS}\n")
    log.info("Saved %s", output)


def plot_pathway(pathway, output="pathway.png"):
    """Generate smooth energy landscape plot."""
    energies, labels = build_reaction_profile(pathway)

    clean = [(i, e, labels[i]) for i, e in enumerate(energies) if e is not None]
    if not clean:
        log.error("No valid energy data for plotting")
        return

    xidx = np.array([p[0] for p in clean])
    yraw = np.array([p[1] for p in clean])
    clean_labels = [p[2] for p in clean]

    y = yraw - yraw[0]

    pchip = PchipInterpolator(xidx, y)
    xs = np.linspace(xidx.min(), xidx.max(), 500)
    ys = pchip(xs)

    plt.figure(figsize=(16, 5))
    plt.plot(xs, ys, color="tab:blue", linewidth=2.5, label="Smooth Pathway (PCHIP)")
    plt.plot(xidx, y, "o", color="tab:red", markersize=5, label="Actual Data")
    plt.xticks(xidx, clean_labels, rotation=90)
    plt.xlabel("Reaction Coordinate", fontsize=13)
    plt.ylabel("Relative Energy (eV)", fontsize=13)
    plt.title("Computed Reaction Energy Pathway", fontsize=15)
    plt.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(output, dpi=300)
    plt.close()
    log.info("Saved %s", output)


def run_landscape(base="saddle_search"):
    """Full landscape pipeline."""
    pathway = extract_pathway(base)
    if not pathway:
        return
    save_csv(pathway)
    plot_pathway(pathway)
