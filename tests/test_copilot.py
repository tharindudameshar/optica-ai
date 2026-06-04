from ml.copilot import DesignCopilot, _parse_nl_spec


def test_parse_nl_cooke():
    spec = _parse_nl_spec("50mm f/5 cooke triplet for visible imaging")
    assert spec.catalog_id == "cooke_triplet"
    assert spec.target_efl_mm == 50.0
    assert spec.target_f_number == 5.0


def test_copilot_propose_traces():
    copilot = DesignCopilot()
    result = copilot.propose("f/4 tessar lens", run_explore=False)
    assert result["validation"]["retraced"] is True
    assert result["trace"]["metrics"]["rms_spot_on_axis_mm"] >= 0
    assert "create_lens" in result["script"]


def test_copilot_script_runs():
    copilot = DesignCopilot()
    result = copilot.propose("achromat doublet", run_explore=False)
    out = copilot.run_script_validation(result["script"])
    assert out["executed"] is True
