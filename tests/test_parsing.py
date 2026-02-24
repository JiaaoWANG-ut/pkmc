"""Unit tests for pkmc.utils.parsing"""

import pytest
from pkmc.utils.parsing import parse_result_energy

SAMPLE_RESULT = """\
===== Dimer Energy Results =====
E_IS_Absolute = -100.000000
E_TS_Absolute = -99.500000
E_FS1_Absolute = -99.800000
E_FS2_Absolute = -100.100000
E_TS_Relative_to_IS = 0.500000
E_FS1_Relative_to_IS = 0.200000
E_FS2_Relative_to_IS = -0.100000
Barrier_TS-IS = 0.500000
Elapsed_time = 12.34

===== Connectivity Verification Summary =====
2P_GEO_NOT_SAME = True
1P_GEO_CONNECT_TO_IS = True
GOOD_TS = True
Disconnect = None
PRODUCT = /abs/path/relaxed_fs1.xyz
"""


def test_parse_result_energy(tmp_path):
    fp = tmp_path / "result_energy.txt"
    fp.write_text(SAMPLE_RESULT)
    d = parse_result_energy(str(fp))
    assert d["Barrier"] == pytest.approx(0.5)
    assert d["GOOD_TS"] is True
    assert d["GEO_DIFF"] is True
    assert d["CONNECT_IS"] is True
    assert d["TS"] == pytest.approx(-99.5)
    assert d["FS1"] == pytest.approx(-99.8)
    assert d["FS2"] == pytest.approx(-100.1)
    assert d["E_IS"] == pytest.approx(-100.0)
    assert d["ProductPath"] is not None


def test_parse_bad_ts(tmp_path):
    content = SAMPLE_RESULT.replace("GOOD_TS = True", "GOOD_TS = False")
    fp = tmp_path / "result_energy.txt"
    fp.write_text(content)
    d = parse_result_energy(str(fp))
    assert d["GOOD_TS"] is False


def test_parse_no_product(tmp_path):
    content = SAMPLE_RESULT.replace(
        "PRODUCT = /abs/path/relaxed_fs1.xyz", "PRODUCT = None"
    )
    fp = tmp_path / "result_energy.txt"
    fp.write_text(content)
    d = parse_result_energy(str(fp))
    assert d["ProductPath"] is None
