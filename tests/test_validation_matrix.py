from pathlib import Path


def test_compatibility_matrix_exists():
    path = Path(__file__).resolve().parents[1] / "validation" / "compatibility_matrix.md"
    text = path.read_text(encoding="utf-8")
    assert "Optiland" in text
    assert "golden_lenses.yaml" in text
    assert "Supported" in text
