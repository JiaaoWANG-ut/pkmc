"""Unit tests for pkmc.promotor"""

import pytest
from pkmc.config import PKMCConfig, PromotionConfig
from pkmc.promotor import collect_results, select_ts


def _make_rows(barriers, good=True):
    return [
        {"Barrier": b, "GOOD_TS": good, "Folder": f"LM_0/{i}",
         "ProductPath": None}
        for i, b in enumerate(barriers)
    ]


def test_select_skips_when_too_few():
    cfg = PKMCConfig()
    cfg.promotion.min_saddle_search_num = 10
    cfg.promotion.confidence_threshold = 0.0
    assert select_ts(_make_rows([0.3, 0.5]), cfg) is None


def test_select_mode0_picks_lowest():
    cfg = PKMCConfig()
    cfg.promotion.mode = 0
    cfg.promotion.min_saddle_search_num = 1
    cfg.promotion.confidence_threshold = 0.0
    cfg.promotion.confidence_window = 0.5
    rows = _make_rows([0.5, 0.3, 0.8])
    chosen = select_ts(rows, cfg)
    assert chosen is not None
    assert chosen["Barrier"] == pytest.approx(0.3)
