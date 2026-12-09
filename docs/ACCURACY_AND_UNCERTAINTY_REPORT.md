# FAST-NUCES Islamabad Campus — Accuracy & Uncertainty Report (Phase 2)

## 1. Coordinate System & Scale Integrity
- **Scene Units:** `1.0 Blender Unit = 1.0 Metre` (`METRIC`, `scale_length = 1.0`), `0` unit/transform validation issues in `validation/technical_audit.json`.
- **Geographic Reference:** WGS84 (`EPSG:4326`) centered at `33.65646587° N, 73.01643648° E` (`3 A.K. Brohi Road, Sector H-11/4, Islamabad`).
- **Projected CRS & Orientation:** UTM Zone 43N (`EPSG:32643`), local `(0, 0)` at `(316073.83 E, 3725831.55 N)`, `+Y = True North` (`UTM grid convergence = -1.10°`), primary campus axis rotated `+30.0°` CCW from East.
- **Elevation Datum:** Local `z = 0` = `542.61 m ASL` (Copernicus/SRTM 30m grid fit); East Computing Terrace (`East_Campus_Graded_Plaza`) standardized at `z = +1.22 m` local.

## 2. Calibration Methodology
Architectural parameters in `measurements/campus_parameters.json` combine:
1. **GIS Vector Anchors (`GIS-01`):** Authoritative polygon footprints for Boundary (`212033242`), Block A (`979951495`), Block B (`979951496`), Block C (`1213959846`), Lawns (`1213959864`), and Cricket Pitch (`1213959858`).
2. **PyCOLMAP 4.2.1 Multi-View SfM:** Sparse metric-relative point clouds across `6p8` (`28/116` frames, `5,889` pts, `0.283 px` mean reproj), `wm8` (`43/100` frames, `15,657` pts, `0.461 px`, `f = 906.75 px`), and `l93` (`92/99` frames, `18,600` pts, `0.528 px` mean reproj).
3. **Constrained SciPy Bundle Adjustment (`solve_campus_metrology.py`) + Multi-View Held-Out PnP:** Simultaneous camera intrinsics/extrinsics & unknown structural heights/bounds solved across 8 reference views (`9.97–30.46 px` RMS), followed by two frozen-geometry held-out verification cameras (`promo_3am/f_022.jpg` -> `15.14 px` RMS, `walk_omh/f_013.jpg` -> `16.17 px` RMS) which detected and corrected an overestimate in the Block A/B dome cupola height.

## 3. Component Confidence & `±1σ` Uncertainty Registry

| Component | Classification | Primary Evidence | Calibrated Dimensions (Phase 2) | Formal / Estimated Uncertainty (`±1σ`) & Notes |
|---|---|---|---|---|
| **Block A (FSM)** | **Measured** (plan & bay layout), **Estimated_Calibrated** (heights) | `GIS-01 (979951495)`, `f_003`, `f_022`, `f_013`, `fsm-photo-3` | Plan `31.50 x 75.40 m` (`+extensions = 37.85 x 79.47 m` model bounds); 4 levels (`15.45 m` eave); 15 bays (`5+5+5`); dome `u=-128.5, r=4.10 m`, `z_max = 24.90 m` | Eave `±2.6 m` (`bundle_solution`), dome cupola tightened to `±1.0 m` (`f_022` + `f_003` + `f_013` consistency). West rear lower windows `Inferred`. |
| **Block B (FSE)** | **Measured** (L-wing plan & courtyard), **Estimated_Calibrated** (heights) | `GIS-01 (979951496)`, `f_005`, `f_017`, `f_013`, `wm8` | Bounds `70.45 x 71.08 m`; `13.6 m` 45° chamfer portal; `19.6 m` 4-bay verandas; dual helical stairs; dome `r=3.35 m`, `z_max = 21.85 m` | Courtyard eave `±1.2 m` (photometric constraint against `f_005` & `f_013`), dome `±1.0 m`. Bundle covariance without close-in floor tie would otherwise leave `±8.2 m`; courtyard PnP narrows vertical scale to `~1.2 m`. West/South outer rear lower bays `Inferred`. |
| **Block C (Computing West)** | **Measured** (footprint & bays), **Estimated_Calibrated** (heights) | `GIS-01 (1213959846)`, `f_004`, `px1/f_006` | `62.70 x 27.77 m` core (`+canopies/awnings = 72.70 x 39.08 m` bounds); `31.65 m` main roof / `34.35 m` penthouse above `+1.22 m` plaza (`z_max = 36.54 m`) | Roof height `±3.6 m` (`bundle_solution` `±3.3–4.7 m` across levels). South rear facade `Inferred`. |
| **Block D (Computing East, ~2025)** | **Estimated_Calibrated** | `campus-1.webp (4K)`, `f_004`, `6p8/f_001/f_002` | `63.50 x 27.70 m` (`u=[0.20, 63.70]`); `9.67 m` skybridge alley to Block C; 4 enclosed skybridges; semi-basement to `z = -1.20 m`; `z_max = 36.07 m` (`Δz = 0.47 m` vs Block C) | Footprint corners `dU_min ±2.1 m`, `dV_max ±4.8 m`, `dU_max ±7.9 m`, height `±3.8–4.8 m`. Absent from `GIS-01`; constrained visually across 3 drone viewpoints. South elevation `Inferred`. |
| **Relocated FAST Mosque** | **Estimated_Calibrated** | `6p8/f_001/f_002`, `e_021`, `f_022`, User Confirmation | `u=[13.0, 41.5], v=[53.5, 67.5]` (`28.5 x 14.0 m` hall + `6.0 x 10.5 m` East annex), `2.2 m` clear north of Basketball court; `z_max = 5.96 m` | Plan `±2.8–4.7 m` (`±6.2 m` outer North wall where trees/parapet occlude), height `±2.5 m`. Prayer hall interior `Unknown`. |
| **Sports Courts & Lawns** | **Verified** | `GIS-01` (`1213959864`, `1213959858`) | `Lawn_FSM` `0.00 m` delta (`20.26 x 75.93 m`), `Pitch_Cricket_Ground` `0.00 m` delta (`106.33 x 109.14 m`), `Lawn_CS` `v_max = 42.0 m` | GIS planar tolerances `±0.2 m`; 3 North solar carports maintain `11.3 m` clear gap north of `Lawn_CS`. |

## 4. Known Scope Boundaries & Honest Limitations
- No global percentage accuracy figure is claimed; accuracy is reported per-component via formal covariance bounds (`±1σ`), landmark PnP reprojection RMS (`9.97–30.46 px` training, `15.14–16.17 px` held-out), and visual overlay comparisons.
- Micro-level moldings, detailed window mullions/handles, interior partitions, vegetation, and photoreal PBR material authoring are intentionally omitted in Phase 2 neutral clay and deferred to Phase 3–5.
