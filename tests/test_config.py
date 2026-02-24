"""Unit tests for pkmc.config"""

import pytest
from pkmc.config import load_config, PKMCConfig, ConfigError


def test_load_missing_file():
    with pytest.raises(ConfigError):
        load_config("/nonexistent/config.yaml")


def test_load_defaults(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text("{}")
    cfg = load_config(str(cfg_file))
    assert isinstance(cfg, PKMCConfig)
    assert cfg.scheduler.max_parallel_task == 25
    assert cfg.promotion.mode == 0


def test_load_nested(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text("promotion:\n  mode: 3\n  temperature: 500\n")
    cfg = load_config(str(cfg_file))
    assert cfg.promotion.mode == 3
    assert cfg.promotion.temperature == 500.0
