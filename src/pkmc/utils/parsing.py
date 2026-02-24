"""Unified parser for result_energy.txt files."""

import os


def parse_result_energy(fp):
    """Parse result_energy.txt and return a dict of extracted values."""
    d = {
        "Barrier": None,
        "GOOD_TS": None,
        "TS": None,
        "FS1": None,
        "FS2": None,
        "GEO_DIFF": None,
        "CONNECT_IS": None,
        "ProductPath": None,
        "E_IS": None,
    }

    folder = os.path.dirname(fp)
    with open(fp) as f:
        lines = f.readlines()

    for L in lines:
        if "Barrier_TS-IS" in L:
            d["Barrier"] = float(L.split("=")[1])
        elif "GOOD_TS" in L:
            d["GOOD_TS"] = ("True" in L)
        elif "E_TS_Absolute" in L:
            d["TS"] = float(L.split("=")[1])
        elif "E_FS1_Absolute" in L:
            d["FS1"] = float(L.split("=")[1])
        elif "E_FS2_Absolute" in L:
            d["FS2"] = float(L.split("=")[1])
        elif "E_IS_Absolute" in L:
            d["E_IS"] = float(L.split("=")[1])
        elif "2P_GEO_NOT_SAME" in L:
            d["GEO_DIFF"] = ("True" in L)
        elif "1P_GEO_CONNECT_TO_IS" in L:
            d["CONNECT_IS"] = ("True" in L)
        elif "PRODUCT" in L:
            v = L.split("=")[1].strip()
            if v != "None":
                d["ProductPath"] = os.path.relpath(os.path.join(folder, v))

    return d
