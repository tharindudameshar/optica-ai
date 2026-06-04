import os
from pathlib import Path

import pytest

# Writable matplotlib cache for headless runs
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".mplconfig"))


@pytest.fixture(scope="session")
def adapter():
    from adapters.optiland.adapter import OptilandAdapter

    return OptilandAdapter()
