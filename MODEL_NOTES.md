# TALYS 2.2 calculation and data conventions

## Model inputs

The calculation uses the deterministic Brosa option in TALYS with fragment evaporation enabled. It requires neither GEF events nor CGMF. Every folder contains the exact input used for its calculation. For [Th-232 at 14 MeV](runs/Th232/E14/input) the input reads

```text
projectile n
element Th
mass 232
energy 14
massdis y
fymodel 1
ffevaporation y
```

For [Am-242m1](runs/Am242m1/E01/input), the line `ltarget 2` follows `mass 242`. Keep this state distinct from the ground state.

The metadata field `e_star_mev` uses `sn_mev + lab_to_cm * e_inc_mev + exc_target_mev`. Use the stored coefficients from [targets.csv](targets.csv) for exact comparisons. The common energy label does not replace the internal TALYS kinematics. The incident energy is in the laboratory frame.

## Observables

* Post-neutron independent yield uses the original FP_yield. Pre-neutron yield uses FF_yield. The number per fission is a fraction, so multiplying it by 100 yields products per 100 fissions. Neither table includes a decay-chain calculation.
* Sum over Z for a mass yield and over A for a charge yield, keeping stage, reaction and energy fixed. The pre and post tables describe two stages of the same calculation.
* The isotope cross sections in mb are separate model outputs. A zero printed yield can coexist with a positive printed cross section. Such rows remain unchanged and appear in the [diagnostic table](audit/zero_yield_positive_xs.csv.gz). The maximum relative post-neutron sum deficit is 0.5105%. No single cause is assigned to this deficit.
* This model route has no sampled event count, random seed or event-based statistical error. The seeds table contains its header only. Blank uncertainty fields do not imply that the model is exact.

## Fissioning parents

Each printed parent cross section is divided by the run's total fission cross section. When the charge of the parent equals that of the entrance compound nucleus, the mass loss is counted as pre-fission neutrons and the chance number equals that count plus one. Branches with a different charge are reported separately. They appear in 1,113 calculations and are excluded from the conditional mean pre-fission neutron count.

The conditional mean divides the sum of the neutron counts weighted by parent cross section by the sum of the same-charge parent cross sections. Unreported categories are left blank. The largest absolute departure of the summed printed fractions from unity is about 4.83 × 10⁻⁶. The original precision is retained without forcing closure.

## Checking the release

Run `python verify.py --full` from the repository root. [Source hashes](audit/source_hashes.csv) describe the original archives and outputs. The [release manifest](audit/SHA256SUMS.csv) covers the distributed files except itself. The uncompressed main table contains 1,247,499 data rows.
