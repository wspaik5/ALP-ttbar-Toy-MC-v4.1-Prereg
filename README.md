# ALP-ttbar Toy MC v4.1 — Pre-Registration

**Position-Only, Full and Two-Stage Material Tags in a Simplified LHCb VELO Geometry, with Three Variants of the Longitudinal Fit Term**

- DOI: [10.5281/zenodo.25194501](https://doi.org/10.5281/zenodo.25194501)
- Related: v4.0c exploratory pilot (DOI: [10.5281/zenodo.25236454](https://doi.org/10.5281/zenodo.25236454); [GitHub](https://github.com/wspaik5/ALP-ttbar-Toy-MC-v4.0c-Material-Category-Fit))
- Predecessors: v4.0 post-registration [10.5281/zenodo.25116853](https://doi.org/10.5281/zenodo.25116853); v4.0b post-registration [10.5281/zenodo.25177633](https://doi.org/10.5281/zenodo.25177633)
- Date: 2026-12-18
- Author: Won Shik Paik (Independent Researcher, Auckland, New Zealand)

A toy Monte Carlo study of a displaced 17 MeV ALP → e⁺e⁻ in tt̄, not a detector simulation. v4.1 returns to the VELO after the v4.0b detour.

## Question

In the simplified VELO of v4.0 the position-only tag (P, λ_pos) gives a slightly lower toy UL proxy than the full material tag (F, λ = position term + Δχ²_3D/2) when the fit term uses the measured vertex position (arm M): R_UL = UL_pos/UL_full = 0.9867 over 100 published seeds. With the true vertex position (arm T), F is clearly better: R_UL = 1.220. Does the longitudinal fit term Δχ²_L account for this ordering?

## Design

| Item | Value |
|---|---|
| Fit-term variants | L0 as published; L1 Δχ²_L removed; L2 band distance capped at 6.25 mm (half the module spacing) before division by σ_z (`fitterm_v41.py`) |
| Methods | P, F, and the two-stage method TS (stage 1 λ_pos keeping ε*, then F); ε* = 0.98, 0.97, in-sample and held-out |
| Seeds | evaluation 500–599 (100, new), calibration j = i + 100 = 600–699 (new); all variants on the same events. Excluded: 50–449 (v3.5–v4.0b), 450–457 and 460 (v4.0c pilot); 461–499 unused |
| Arms, overlay | T, M (primary), M0; x ∈ {0, 25, 50, 100, 200, 400} |
| Unchanged | geometry, 17 MeV ALP, resolutions, field, tags, scans, stage-1 rule, held-out calibration (published v4.0 code path); fit-noise scale τ0 as published in every variant |
| Reported without predictions | S and B of each method; S, B, UL at the fixed threshold λ ≥ 9 (no mass window); median time per candidate of λ_pos and of the full tag on the run hardware |

The L2 cap acts only between z = 168.75 and 180 mm (6.6% of the fiducial range).

## Gates and predictions

| ID | Tier | Criterion (means over seeds 500–599) |
|---|---|---|
| G0 | Gate | L0 through the v4.1 worker path on v4.0 seeds 250–299 reproduces all 900 published v4.0 VELO rows (relative 1e-9; thresholds and flags exact; every (seed, arm, x) once); L0 fit term bit-identical to the frozen function |
| G1 | Gate | v4.0 structural checks per variant; rows exact with j = i + 100; worker state exact; stage-1 quantities identical across variants |
| G2 | Gate | ≤ 5% of seeds at the λ = 100 ceiling with B > 0, every variant, arm, x, budget, mode |
| C1 | Core | mean R_UL < 1 (L0, arm M, x = 0) |
| C2 | Core | \|R_UL(L1) − 1\| < \|R_UL(L0) − 1\| (arm M, x = 0) |
| C3 | Core | \|R_UL(L2) − R_UL(L0)\| < 0.005 (arm M, x = 0) |
| C4 | Core | ρ_ho(0.97) < 1.01 at x = 0, 25, 50, 100, 200 (L0, arm M) |
| S1 | Secondary | \|f_fit_ho(0.97) − 0.8293887583\| < 0.02 (L0, arm M, x = 0; reference = mean of the 50 published v4.0 seeds 250–299) |
| S2 | Secondary | R_UL(L0, arm T, x = 0) > 1.10 |
| S3 | Secondary | R_UL(L1, T, x = 0) < R_UL(L0, T, x = 0) − 0.10 |
| S4 | Secondary | ρ_ho(0.98) < 1.005 (L0, M, x = 0) |
| S5 | Secondary | ρ_ho(0.97) < 1.01 for L0, L1, L2 (M, x = 0) |
| D1 | Diagnostic | \|R_UL(L2) − R_UL(L0)\| < 0.005 at every x (arm M) |
| D2 | Diagnostic | rounded R_UL (L0, arm M) is below 1 at some x and above 1 at another; values equal to 1 count as neither |

ρ = UL_2s/UL_full (cost of TS). Means and derived differences are rounded to 10 decimals; a value equal to a margin is REFUTED.

**Verdict:** NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 is not evaluable; SUPPORTED if C1–C4 are all confirmed; NOT SUPPORTED if C1 and C2 are both refuted; PARTIAL otherwise.

## No pilot

Seeds 500–699 have not been run. Variants L1 and L2 have been run only in the smoke test on unregistered seed 0 (PASS/FAIL only).

**Disclosure:** during code testing, the timing record of seed 0 was printed: 0.51 µs per candidate for λ_pos and 0.68 µs for the full tag. For that reason no timing prediction is made.

**Seed range moved before publication:** the unpublished first draft reserved seeds 450–549 (evaluation) and 550–649 (calibration). The v4.0c exploratory pilot (DOI: [10.5281/zenodo.25236454](https://doi.org/10.5281/zenodo.25236454); [GitHub](https://github.com/wspaik5/ALP-ttbar-Toy-MC-v4.0c-Material-Category-Fit)), published before this pre-registration, used seeds 450–457 and 460 (published fit term L0, arm M, x = 0). To keep every registered seed unseen, the ranges were moved to 500–599 / 600–699 and G0, the smoke test and the logic tests were rerun. Nothing else changed.

## Future directions

Plan only; each later study has its own pre-registration. Order: v4.1 → v4.0c follow-up → v4.2 → later items.

- **v4.0c follow-up (next, before v4.2): material categories in a joint mass fit.** It follows the rare-decay strategy described by E. Smith (Beyond Standard, 1 Dec 2026) and used in LHCb B → μ⁺μ⁻ measurements (arXiv:2611.00230): split candidates into categories of different background level and fit them together. Here a candidate is *near* if its reconstructed z lies within the band half-width plus 2σ_z of the centre of any material band, and *far* otherwise. The pilot found the expected-limit indicator 7.3% lower than for a single spectrum (one setting, eight seeds, fixed templates). The follow-up freezes the category rule and bins on calibration seeds, evaluates on new seeds, uses a shared background model with normalisation and shape variations, adds one non-zero overlay, and reports the ratio with its precision, plus the diagnostic with the final full-tag threshold released (categories kept).
- **v4.2: VELO-like response.** VELO-scale vertex resolution and the nearly field-free region, one change at a time, then an η scan. It will also show whether the category gain grows with finer resolution.
- **Later:** a stage-1 score with a kinematic term; non-uniform material changes.
- **LHCb and FCC-ee.** LHCb displaced searches veto material using a VELO material map; the questions here are toy versions of the veto-or-categorise choice. FCC-ee vertex detectors are much thinner, so whether categories still help when conversions are rare is a later extension.
- **Possible implications.** If C2 is confirmed, the arm-M ordering traces to the longitudinal term. If the category gain survives, material proximity is useful both as a cut and as a fit category; a null result would show the cut already uses most of that information. These are toy-model statements, not LHCb or FCC-ee sensitivity predictions.

## Pre-freeze checks

- **G0 (closure):** PASS. 900 rows, 0 mismatches, max relative deviation 0, L0 identity exact.
- **Smoke test:** PASS.
- **Logic tests:** 65 passed, 0 failed.

## Reproduce

```
python run_v41_prereg.py --closure   # G0 only (~12 min on 2 cores)
python run_v41_prereg.py --smoke     # pass/fail only
python logic_tests_v41.py
python analytic_expectations_v41.py
python run_v41_prereg.py             # registered run (after publication), ~70 min on 2 cores
```

Requires Python 3, NumPy, SciPy, Matplotlib and ReportLab. The frozen modules are MD5-verified at start-up.

## License

Code: MIT. Text and figures: CC BY 4.0.
