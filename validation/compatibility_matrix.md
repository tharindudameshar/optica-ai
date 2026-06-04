# Optica AI — Engine Compatibility Matrix

Validation date: 2026-06-04  
Physics engine: **Optiland** (primary)  
Analysis engine: **Prysm** (PSF/MTF from OPD)

## Legend

| Status | Meaning |
|--------|---------|
| Supported | Implemented and covered by golden tests or API |
| Partial | Available in engine; thin or experimental wrapper in Optica AI |
| Planned | Roadmap (Phase 2+) |
| N/A | Not in open stack v1 |

## Feature matrix vs Zemax OpticStudio

| Capability | Optiland | Optica AI v0.2 Studio | Zemax parity |
|------------|----------|----------------------|--------------|
| Sequential ray trace | Yes | Supported | Partial |
| 2D Layout editor view | Yes | Supported (studio) | Partial |
| Lens Data Editor (surface table) | Yes | Supported (read-only) | Partial |
| Spot diagram / RMS spot | Yes | Supported | Partial |
| Ray fan | Yes | Supported (studio) | Partial |
| FFT MTF vs field | Yes | Supported (studio) | Partial |
| FFT PSF 2D / 3D | Yes | Supported (studio) | Partial |
| Field curvature / distortion | Yes | Supported (studio) | Partial |
| Paraxial data (EFL, F/#) | Yes | Supported | Partial |
| Merit function optimization | Yes | Supported | Partial |
| Native .opld / JSON I/O | Yes | Supported | N/A |
| Zemax .zmx import | Yes (Optiland) | Supported (studio upload) | Partial |
| Tolerancing / Monte Carlo | Yes (Optiland) | Planned | Planned |
| Coatings / polarization | Yes | Partial | Planned |
| Non-sequential stray light | Partial | N/A | N/A |
| Physical optics POP (full) | Partial | Partial (Prysm MTF) | Partial |
| CAD integration | No | N/A | N/A |
| AI design copilot | N/A | Supported | Differentiator |
| Surrogate merit exploration | N/A | Supported | Differentiator |

## Golden validation corpus

Nine catalog lenses are regression-tested against [`golden_lenses.yaml`](golden_lenses.yaml):

- cooke_triplet, cemented_achromat, tessar, double_gauss, petzval
- telescope_doublet, singlet_stop_surf2, edmund_49_847, eyepiece_erfle

Metrics: effective focal length (paraxial f2), F/# from EPD, on-axis RMS spot size (8 rays, primary wavelength).

## Optional Zemax cross-check

If you have Ansys Zemax OpticStudio, use **ZOS-API** only to compare exported `.zmx` systems against Optiland import — not as the Optica AI runtime. Document any deltas in `validation/zemax_notes.md` (user-maintained).

## Known limitations (v0.1)

- Copilot uses heuristics + optional OpenAI API; all metrics are re-traced in Optiland.
- Surrogate model is catalog-specific and valid only for ranking perturbations.
- Prysm MTF uses FFT focus from gridded OPD; not a full FFT MTF operand like OpticStudio FFT MTF.
- `edmund_49_847` has large RMS spot in catalog baseline — included as stress test, not quality target.
