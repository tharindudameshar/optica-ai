"""Merit function helpers built on Optiland optimization operands."""

from __future__ import annotations

from optical_core.catalog import create_lens
from optical_core.schema import (
    DesignSpec,
    OptimizationConfig,
    OptimizationOperandSpec,
    OptimizationVariableSpec,
)

DEFAULT_RMS_OPERAND = OptimizationOperandSpec(
    operand_type="rms_spot_size",
    target=0.02,
    weight=1.0,
    surface_number=-1,
    field_hx=0.0,
    field_hy=0.0,
    num_rays=12,
)


def default_optimization_config(catalog_id: str) -> OptimizationConfig:
    """Reasonable starter merit for catalog lenses."""
    variables = [
        OptimizationVariableSpec(variable_type="radius", surface_number=2),
        OptimizationVariableSpec(variable_type="radius", surface_number=4),
        OptimizationVariableSpec(variable_type="thickness", surface_number=3),
    ]
    if catalog_id == "cooke_triplet":
        pass
    elif catalog_id in ("cemented_achromat", "telescope_doublet"):
        variables = [
            OptimizationVariableSpec(variable_type="radius", surface_number=1),
            OptimizationVariableSpec(variable_type="radius", surface_number=2),
        ]
    operands = [
        DEFAULT_RMS_OPERAND,
        OptimizationOperandSpec(
            operand_type="rms_spot_size",
            target=0.03,
            weight=0.5,
            surface_number=-1,
            field_hx=0.0,
            field_hy=0.7,
            num_rays=12,
        ),
    ]
    return OptimizationConfig(
        operands=operands,
        variables=variables,
        maxiter=25,
    )


def design_spec_from_catalog(catalog_id: str) -> DesignSpec:
    return DesignSpec(
        name=catalog_id,
        catalog_id=catalog_id,
        optimization=default_optimization_config(catalog_id),
    )


def resolve_design(spec: DesignSpec):
    lens = create_lens(spec.catalog_id)
    return lens, spec
