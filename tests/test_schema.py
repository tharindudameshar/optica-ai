from optical_core.merit import design_spec_from_catalog
from optical_core.schema import DesignSpec, OpticalSystemRecord


def test_design_spec_roundtrip():
    spec = design_spec_from_catalog("cooke_triplet")
    raw = spec.model_dump_json()
    again = DesignSpec.model_validate_json(raw)
    assert again.catalog_id == "cooke_triplet"
    assert again.optimization is not None
    assert len(again.optimization.variables) >= 1


def test_record_schema_version():
    spec = design_spec_from_catalog("tessar")
    record = OpticalSystemRecord(design=spec)
    assert record.schema_version == "1.0"
