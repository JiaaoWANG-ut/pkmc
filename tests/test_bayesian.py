"""Unit tests for pkmc.bayesian"""

import pytest
from pkmc.config import PKMCConfig
from pkmc.bayesian import bayesian_batch_analysis


def test_empty_barriers():
    cfg = PKMCConfig()
    conf, e_min, _ = bayesian_batch_analysis([], 0, cfg)
    assert conf == 0.0
    assert e_min is None


def test_single_barrier():
    cfg = PKMCConfig()
    conf, e_min, _ = bayesian_batch_analysis([0.5], 10, cfg)
    assert e_min == pytest.approx(0.5)
    assert 0.0 < conf < 1.0


def test_many_barriers_high_confidence():
    cfg = PKMCConfig()
    barriers = [0.3] * 20 + [0.5] * 5
    conf, e_min, _ = bayesian_batch_analysis(barriers, 30, cfg)
    assert e_min == pytest.approx(0.3)
    assert conf > 0.9
