"""Unit tests for pkmc.utils.layers"""

import pytest
from pkmc.utils.layers import find_max_LM


def test_find_max_LM_no_dir(tmp_path):
    assert find_max_LM(str(tmp_path / "nonexistent")) is None


def test_find_max_LM_empty(tmp_path):
    assert find_max_LM(str(tmp_path)) is None


def test_find_max_LM_single(tmp_path):
    (tmp_path / "LM_0").mkdir()
    assert find_max_LM(str(tmp_path)) == 0


def test_find_max_LM_multiple(tmp_path):
    for i in [0, 1, 3]:
        (tmp_path / f"LM_{i}").mkdir()
    assert find_max_LM(str(tmp_path)) == 3


def test_find_max_LM_ignores_non_lm(tmp_path):
    (tmp_path / "LM_2").mkdir()
    (tmp_path / "other_dir").mkdir()
    assert find_max_LM(str(tmp_path)) == 2
