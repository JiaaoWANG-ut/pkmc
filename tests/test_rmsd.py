"""Unit tests for pkmc.utils.rmsd"""

import numpy as np
import pytest
from pkmc.utils.rmsd import rmsd_align


def test_identical_structures():
    P = np.array([[0,0,0],[1,0,0],[0,1,0]], dtype=float)
    assert rmsd_align(P, P.copy()) == pytest.approx(0.0, abs=1e-10)


def test_pure_translation_invariant():
    P = np.array([[0,0,0],[1,0,0],[0,1,0]], dtype=float)
    Q = P + np.array([5, 3, 2])
    assert rmsd_align(P, Q) == pytest.approx(0.0, abs=1e-10)


def test_pure_rotation_invariant():
    P = np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0]], dtype=float)
    theta = np.pi / 4
    R = np.array([[np.cos(theta), -np.sin(theta), 0],
                  [np.sin(theta),  np.cos(theta), 0],
                  [0, 0, 1]])
    Q = P @ R.T
    assert rmsd_align(P, Q) == pytest.approx(0.0, abs=1e-10)


def test_known_displacement():
    P = np.array([[0,0,0],[1,0,0],[2,0,0]], dtype=float)
    Q = P.copy()
    Q[0] += np.array([0, 1, 0])
    result = rmsd_align(P, Q)
    assert result > 0.0
    assert result == pytest.approx(rmsd_align(Q, P), abs=1e-10)


def test_atom_count_mismatch():
    P = np.array([[0,0,0],[1,0,0]])
    Q = np.array([[0,0,0]])
    with pytest.raises(ValueError):
        rmsd_align(P, Q)
