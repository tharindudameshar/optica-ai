import pytest

from adapters.optiland.adapter import OptilandAdapter
from adapters.prysm.adapter import PrysmAnalysisAdapter


@pytest.mark.slow
def test_mtf_from_cooke(adapter: OptilandAdapter):
    lens = adapter.load_catalog("cooke_triplet")
    prysm = PrysmAnalysisAdapter()
    mtf = prysm.compute_mtf_from_lens(lens, num_rays=12, grid_size=64)
    assert len(mtf.frequency_cy_per_mm) > 5
    assert max(mtf.mtf_tangential) <= 1.05
    assert mtf.mtf_tangential[0] >= 0.9
