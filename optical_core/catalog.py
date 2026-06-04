"""Catalog of sample lenses mapped to Optiland constructors."""

from __future__ import annotations

from typing import Callable

from optiland.samples import (
    CementedAchromat,
    CookeTriplet,
    DoubleGauss,
    Edmund_49_847,
    EyepieceErfle,
    PetzvalLens,
    SingletStopSurf2,
    TelescopeDoublet,
    TessarLens,
)

CatalogFactory = Callable[[], object]

CATALOG_LENSES: dict[str, CatalogFactory] = {
    "cooke_triplet": CookeTriplet,
    "cemented_achromat": CementedAchromat,
    "tessar": TessarLens,
    "double_gauss": DoubleGauss,
    "petzval": PetzvalLens,
    "telescope_doublet": TelescopeDoublet,
    "singlet_stop_surf2": SingletStopSurf2,
    "edmund_49_847": Edmund_49_847,
    "eyepiece_erfle": EyepieceErfle,
}


def list_catalog() -> list[str]:
    return sorted(CATALOG_LENSES.keys())


def create_lens(catalog_id: str):
    if catalog_id not in CATALOG_LENSES:
        raise KeyError(
            f"Unknown catalog_id '{catalog_id}'. Choose from: {', '.join(list_catalog())}"
        )
    return CATALOG_LENSES[catalog_id]()
