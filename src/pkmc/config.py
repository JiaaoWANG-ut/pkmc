"""PKMC configuration system."""

import os
from dataclasses import dataclass, field
from typing import Optional

import yaml

from pkmc import ConfigError


@dataclass
class DimerDisplacementConfig:
    method: str = "gauss"
    gauss_std: float = 0.3
    number_of_atoms: int = 3
    center_element: Optional[str] = "Li"
    center_indices: Optional[list] = None


@dataclass
class DimerConfig:
    separation: float = 0.001
    max_num_rot: int = 10
    f_rot_min: float = 0.02
    order: int = 1
    maximum_translation: float = 0.1
    fmax: float = 0.05
    fmax_relax: float = 0.01
    displacement: DimerDisplacementConfig = field(default_factory=DimerDisplacementConfig)


@dataclass
class CalculatorConfig:
    type: str = "nep"
    model_path: str = "./nep.txt"
    params: dict = field(default_factory=dict)


@dataclass
class SchedulerConfig:
    max_parallel_task: int = 25
    saddle_search_dir: str = "saddle_search"
    inprocess: bool = False


@dataclass
class BayesianConfig:
    alpha: float = 0.5
    beta: float = 0.5
    r_mode: str = "one"
    batch_confidence_threshold: float = 0.90
    min_barrier_wall: float = 0.10
    delta_near: float = 0.2
    gamma_dup: float = 0.7


@dataclass
class PromotionConfig:
    mode: int = 0
    min_saddle_search_num: int = 20
    saddle_min_energy: float = 0.1
    confidence_threshold: float = 0.8
    confidence_window: float = 0.1
    temperature: float = 300.0
    high_barrier_min: float = 0.5
    bayesian: BayesianConfig = field(default_factory=BayesianConfig)


@dataclass
class RunnerConfig:
    loop_interval: int = 10


@dataclass
class PKMCConfig:
    calculator: CalculatorConfig = field(default_factory=CalculatorConfig)
    dimer: DimerConfig = field(default_factory=DimerConfig)
    scheduler: SchedulerConfig = field(default_factory=SchedulerConfig)
    promotion: PromotionConfig = field(default_factory=PromotionConfig)
    runner: RunnerConfig = field(default_factory=RunnerConfig)


def _dict_to_dataclass(cls, data):
    """Recursively convert a dict to a dataclass instance."""
    if not isinstance(data, dict):
        return data
    fieldtypes = {f.name: f.type for f in cls.__dataclass_fields__.values()}
    kwargs = {}
    for k, v in data.items():
        if k in cls.__dataclass_fields__:
            ft = cls.__dataclass_fields__[k].type
            # Resolve string annotations
            if isinstance(ft, str):
                ft = eval(ft)
            if hasattr(ft, '__dataclass_fields__') and isinstance(v, dict):
                kwargs[k] = _dict_to_dataclass(ft, v)
            else:
                kwargs[k] = v
    return cls(**kwargs)


def load_config(path="config.yaml"):
    """Load and validate PKMC configuration from a YAML file."""
    if not os.path.isfile(path):
        raise ConfigError(f"Config file not found: {path}")
    with open(path) as f:
        raw = yaml.safe_load(f) or {}
    return _dict_to_dataclass(PKMCConfig, raw)
