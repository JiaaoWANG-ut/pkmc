"""RMSD alignment using Kabsch algorithm."""

import numpy as np


def rmsd_align(P, Q):
    """RMSD after optimal rotation alignment using Kabsch algorithm."""
    P = np.array(P, dtype=float)
    Q = np.array(Q, dtype=float)
    if len(P) != len(Q):
        raise ValueError("Atom numbers differ!")
    P = P - P.mean(axis=0)
    Q = Q - Q.mean(axis=0)
    C = np.dot(P.T, Q)
    V, S, W = np.linalg.svd(C)
    if (np.linalg.det(V) * np.linalg.det(W)) < 0.0:
        V[:, -1] = -V[:, -1]
    U = np.dot(V, W)
    P_rot = np.dot(P, U)
    return np.sqrt(((P_rot - Q) ** 2).sum() / len(P))
