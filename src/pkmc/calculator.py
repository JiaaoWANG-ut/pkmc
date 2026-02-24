"""Calculator factory."""

import importlib

from pkmc import CalculatorError
from pkmc.config import CalculatorConfig

_predict_unit_cache = {}


def make_calculator(cfg: CalculatorConfig):
    """Create an ASE calculator from config."""
    if cfg.type == "morse":
        from pkmc.calculators.morse import Morse
        return Morse(**cfg.params)
    elif cfg.type == "emt":
        from ase.calculators.emt import EMT
        return EMT()
    elif cfg.type == "fairchem":
        try:
            from fairchem.core import FAIRChemCalculator, pretrained_mlip
        except ImportError:
            raise CalculatorError("fairchem not installed")
        import os, torch
        # Prevent torch.compile SymInt errors during repeated dimer calls
        os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")
        torch._dynamo.config.suppress_errors = True
        model_name = cfg.params.get("model", "uma-s-1")
        task = cfg.params.get("task", "omat")
        device = cfg.params.get("device", None)
        cache_key = (model_name, device)
        if cache_key not in _predict_unit_cache:
            _predict_unit_cache[cache_key] = pretrained_mlip.get_predict_unit(model_name, device=device)
        return FAIRChemCalculator(_predict_unit_cache[cache_key], task_name=task)
    elif cfg.type == "nep":
        try:
            from calorine.calculators import CPUNEP
        except ImportError:
            raise CalculatorError("calorine not installed for NEP calculator")
        return CPUNEP(cfg.model_path)
    elif cfg.type == "custom":
        try:
            module = importlib.import_module(cfg.params["module"])
            cls = getattr(module, cfg.params["class"])
            kw = {k: v for k, v in cfg.params.items() if k not in ("module", "class")}
            return cls(**kw)
        except Exception as e:
            raise CalculatorError(f"Failed to load custom calculator: {e}")
    else:
        raise CalculatorError(f"Unknown calculator type: {cfg.type}")
