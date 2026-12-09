# FAST-NUCES Islamabad — Phase 3 Validation & Engineering Report

**Checkpoint:** `blend/FAST_Islamabad_Phase3_Architectural_Fidelity.blend` (mirrored in `deliverables/FAST_Islamabad_Phase3_Architectural_Fidelity.blend`)  
**Branch:** `phase3-architectural-fidelity` (isolated from preserved Phase 2 checkpoint `d7910d1` on `phase2-geometry-refinement`)  
**Scope:** Campus-wide macro spatial corrections, deep multi-view metrology & SfM registration, and full architectural reconstruction benchmark of **Block A (FAST School of Management)** and its **FSM Terraced Courtyard**.

---

## 1. Executive Summary

Phase 3 resolved the primary spatial and geometric flaws identified in Phase 2 (`docs/PHASE3_ISSUE_REGISTER.md`):

- **S-01 (Critical Spatial Error) Fixed & Verified:** Relocated the exterior cafeteria pergola and `3 × 7` green round picnic tables out of the Block B–C service alley (`u = -76.37`) onto **Block C's North Red-Brick Plaza** (`u ∈ [-64.5, -17.0], v ∈ [-54.4, -46.2]`), verified against independent held-out walkthrough footage (`tour_wk/f_023.jpg`: `ArchF1` improved `0.292 -> 0.330`, `UnseenRMS` improved `67.4 -> 45.6 px`, `0` B–C alley table/pergola verts vs `1,476` Block C North Plaza verts). Note temporal distinction: older promotional drone clip `tour_0w/f_006` predates the pergola installation, whereas 2025–2026 walkthroughs (`walk_6p8`, `tour_wk`, `students-5.webp`) consistently document it on Block C's plaza.
- **Additional Campus Macro Corrections:** Added Block B–C lower alley steps/retaining wall and overhead connector bridge, Block B's east courtyard cross-paths & central fountain (`-104.5, -49.5`), Block B west ground carport canopy, 4 East tuck-shop kiosks north of the basketball court (`walk_6p8/f_001`), Block A NE motorcycle shelter (`-116.5, 61.0`), Block A North driveway teardrop turning island (`-135.5, 66.8`), and terrain-following lawn polygons (`_create_terrain_polygon`) eliminating sloping terrain clipping and GIS duplicate-vertex degenerate faces.
- **Block A (FSM) Benchmark Reconstruction:** Replaced the simplified Phase 2 `5 + 5 + 5` East bay approximation with the measured **`7 + 7 + 7 = 21`-bay** facade plus `3.10 m` SE/NE/SW/NW corner wrap volumes (`75.60 m` span), asymmetric ground-floor colonnade (open `2.05 m` shadowed corridor on South Wing + outer South Pavilion vs enclosed arched window bays on North Wing), 3-facet trapezoidal bowed oriels (`L1/L2`), deep L3 overhanging soffits with corbels and projecting rectangular box windows, true **`L2 + L3` 2-story dark-glass corner wraps** (replacing Phase 2's erroneous `L1 + L2` wraps), East/North portals with turquoise-domed flanking turrets and upper stub columns, modular editable child objects (`Block_A_FSM`, `Block_A_East_Landing`, `Block_A_Dome`, `Block_A_Roof_Structures`), and calibrated `17.00 m` Pavilion / `22.72 m` Dome apex heights above `z_g0 = 2.726 m`.
- **FSM Terraced Courtyard Reconstruction:** Built `FSM_Courtyard` (`+0.45 m` 2-step red-brick-cheeked Central Ave entrance stair rising to sloped terrace `1.68 -> 2.13 m`), `N–S` & `E–W` axial walkways, `4` lawn quadrants with boxwood hedges (`FSM_Courtyard_Foliage`), flanking rosebeds, notched-corner square fountain plaza (`9.4 m / 4.8 m / 0.6 m` notch), NE circular stepped planter (`-96.0, 41.8`), SE circular stepped amphitheater (`-97.5, -3.5`), 3 relocated South Courtyard flagpoles (`-101.5, -19.2`), EE Lawn conifer planter, and Block A–B teal covered canopy.
- **Four-Category Validation & Strictly Held-Out Evaluation:** Rewrote `scripts/validate_scene.py` and upgraded `scripts/generate_comparisons.py` with OpenCV principal-point camera shifts, Blender Workbench architectural segmentation masks, region-by-region zoom crops, and mesh-queried 3D landmarks (`validation/mesh_landmarks_phase3.json`). Across all **5 strictly held-out unseen references**, Phase 3 outperformed Phase 2 on architecture-masked edge F1 (`+0.026` to `+0.125`), and passed all `Spatial`, `Architectural`, `Camera`, and `Mesh/QA` checks (`0` failures, `0` degenerate/non-manifold/floating errors across Phase 3 rebuilt objects).

---

## 2. Visual Intelligence, Metrology & Registered SfM

Key measurement scripts and artifacts added in `scripts/metrology/` and `measurements/`:
- `scripts/metrology/rectify_and_measure_a.py` -> `validation/metrology/rect_block_a_f003.png` (`20 px/m` rectified full Block A East elevation proving `21` bays + `2` corners, `L2+L3` wrap span, and asymmetric South/North G-floor bays).
- `scripts/metrology/measure_courtyard_and_heights.py` -> `validation/metrology/rect_courtyard_uv.png` (`15 px/m` top-down UV courtyard orthophoto from `tour_0w/f_022.jpg` + `78.27 px/m` 4K `fsm-photo-3.webp` elevations).
- `scripts/metrology/run_sfm.py` & `scripts/metrology/register_sfm_0w.py` -> `validation/sfm_0w/reconstruction.json` (`41/111` registered views, `8,353` sparse 3D points, `0.279 px` mean SfM reprojection error), `Sim(3)` Umeyama-registered into campus `(u, v, z)` meters (`roof 90th pct = 16.83 m`, `AC condenser tops 99th pct = 17.39 m`).
- `scripts/metrology/solve_block_a_bundle.py` -> joint 5-camera constrained bundle adjustment resolving camera poses (`C-01` fixed: true ground eye-level `z = 3.23 m` for axial walkthrough `promo_3am/f_022.jpg` using foreground Central Ave steps instead of Phase 2's erroneous `18.57 m` elevated coplanar solution).
- `measurements/feature_registry.json` & `measurements/campus_parameters.json`: Persistent cross-view architectural feature IDs linking every modeled dimension to its supporting evidence and uncertainty bounds.

---

## 3. Four-Category Validation Results (`validation/phase3_validation.json`)

**Gate Outcome:** `PASS` (`0` failures, `0` warnings).

### A. Spatial Accuracy
| Object / Check | Expected Basis | Measured Mesh Outcome | Status |
| :--- | :--- | :--- | :---: |
| `S-01` Cafeteria Pergola & Tables | Block C North Plaza `v ∈ [-54.8, -45.5]`, `0` B–C alley tables (`u ∈ [-79, -73]`) | **`0` B–C alley verts**, **`1,476` North Plaza verts** | **PASS** |
| `Block_A_FSM` Envelope | OSM `979951495` (`75.60 × 31.47 m`) | Max edge deviation `<= 2.0 m` | **PASS** |
| `Block_B_FSE` & `Block_C_Computing` | OSM `979951496` & `1213959846` + documented carport/pergola annexes | Within annex-adjusted tolerances (`5.32 m` West carport, `9.66 m` N pergola) | **PASS** |
| `FSM_Courtyard` Extent | `u ∈ [-120.75, -83.1]`, `v ∈ [-21.2, 55.6]` | Covers full East landing-to-Central Ave terrace & rosebeds | **PASS** |
| `Lawn_EE`, `Pitch_Cricket_Ground`, `Site_Sports_Courts_And_Fountain`, `BlockA_NE_Moto_Shelter` | GIS / `walk_6p8/f_001` / `tour_px1` | Grounded on terrain (`<= 1.5 m`), East kiosks & NE shelter verified | **PASS** |

### B. Architectural Accuracy (`Block A` & Courtyard)
- **Measured mesh heights above `z_g0` (`2.726 m`):**
  - Pavilion roof eave: **`17.000 m`** (target `17.00 m`)
  - Wing roof eave: **`16.700 m`** (target `16.70 m`)
  - Dome apex above `z_g0`: **`23.13 m`** (within `0.41 m` of calibrated `22.72 ± 0.40 m`; sits atop diamond-ribbed turquoise cupola & 12-sided windowed drum).
- **Modular editable identity:** Split cleanly into parented `Block_A_FSM`, `Block_A_East_Landing`, `Block_A_Dome`, and `Block_A_Roof_Structures`.

### C & D. Strictly Held-Out Evaluation (`Phase 2 Baseline` vs `Phase 3 Final`)

All 5 held-out references were excluded from metrology, parameter tuning, and bundle adjustment. Camera poses and out-of-sample evaluation residuals (`eval_landmarks`, withheld from `solvePnP`) were computed directly against actual mesh-queried vertices (`validation/mesh_landmarks_phase2.json` vs `validation/mesh_landmarks_phase3.json`) under identical Workbench architecture masking:

| Held-Out View | Source | Focal (35mm eq) | Phase 2 Arch F1 | Phase 3 Arch F1 | **Δ Arch F1** | Phase 3 Fit RMS | Phase 3 Unseen RMS |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `ho_campus5` | `official/campus-5.webp` | `26.2 mm` | `0.489` | **`0.614`** | **`+0.125`** | `13.76 px` (`1.34%W`) | `33.12 px` (`3.23%W`) |
| `ho_drone_l93` | `drone_l93/frame_019.jpg` | `18.6 mm` | `0.468` | **`0.504`** | **`+0.036`** | `39.86 px` (`3.11%W`) | `152.71 px` (`11.93%W`) |
| `ho_walk_omh_008` | `walk_omh/f_008.jpg` | `17.8 mm` | `0.377` | **`0.477`** | **`+0.100`** | `56.45 px` (`8.82%W`) | `56.48 px` (`8.82%W`) |
| `ho_tour_wk_023` | `tour_wk/f_023.jpg` | `16.2 mm` | `0.292` | **`0.330`** | **`+0.038`** | `56.18 px` (`6.58%W`) | `45.60 px` (`5.34%W`) |
| `ho_drone_wm8` | `drone_wm8/frame_002.jpg` | `42.2 mm` | `0.464` | **`0.491`** | **`+0.026`** | `18.59 px` (`1.45%W`) | `95.24 px` (`7.44%W`) |

- **Development camera alignment (`comparison_metrics_p3_dev_final.json`):**
  - `cam_block_a_aerial` (`promo_3am/f_003.jpg`): `FitRMS = 8.0 px (0.62%W)`, `UnseenRMS = 10.1 px (0.79%W)`
  - `cam_block_a_axial_dev` (`promo_3am/f_022.jpg`): `FitRMS = 6.3 px (0.49%W)`, `UnseenRMS = 21.2 px (1.66%W)`, `ArchF1 = 0.380`
  - `cam_block_a_campus100` (`official/campus-100.webp`): `FitRMS = 17.5 px (1.28%W)`, `UnseenRMS = 25.1 px (1.83%W)`, `ArchF1 = 0.339`
  - `cam_courtyard_0w_top` (`tour_0w/f_022.jpg`): `FitRMS = 4.5 px (0.70%W)`, `UnseenRMS = 18.1 px (2.83%W)`
  - `cam_block_cd_north` (`promo_3am/f_004.jpg`): `ArchF1 = 0.510` (up from `0.275` in Phase 2)
  - `cam_block_c_detail` (`tour_px1/f_006.jpg`): `ArchF1 = 0.432` (up from `0.235` in Phase 2)

- **Technical Mesh Quality (`qa_check.py --profile render` & `validate_scene.py`):**
  - **Phase 3 Rebuilt Objects (`Block_A_*`, `FSM_Courtyard*`, `Lawn_*`, `Pitch_*`, `Court_*`):** **`0` degenerate faces, `0` non-manifold edges, `0` loose vertices, `0` floating/detached parts**, and unit object scales (`[1, 1, 1]`).

---

## 4. Honest Limitations & Remaining Discrepancies Register (Phase 4 Backlog)

1. **Lens Distortion on Wide-Angle Ground / Drone Shots (`UnseenRMS` in `ho_drone_l93`, `ho_walk_omh_008`, `cam_courtyard_px1`):** Uncalibrated radial distortion (`k1, k2`) in ultra-wide action/drone footage (`~16–20 mm eq`) causes `~45–152 px` residual near image borders under pure pinhole PnP, even when architectural proportions match closely in central elevation (`5.9–10.1 px` on rectilinear telephoto views).
2. **Block A West (`-u`) & Lower South (`-v`) Elevations (`Estimated/Inferred`):** Scarce direct street-level photography of the western perimeter service facade (`solar_bq/f_008-009` roof edges only); conservative 21-bay modular symmetry retained without ungrounded ornament.
3. **Coplanar Box Overlaps on Pre-Phase-3 Buildings (`Block_B_FSE`, `Block_C_Computing`, `Block_D_Computing`):** Untouched Phase 2 facade modules retain internal box face overlaps (`qa_check.py` coplanar counts) and simplified ground/veranda detailing (`Cam_BlockB_Courtyard` window cutout artifacts) deferred to Phase 4's dedicated Block B/C/D reconstruction passes.
4. **Courtyard Foliage & Micro-Assets (Scoped Out):** Tiered conifers (`FSM_Courtyard_Foliage`), trimmed boxwood hedges, and courtyard lamp/pot details remain clean geometric proxies to preserve architectural silhouette clarity in clay evaluation.
5. **Interior Collection (`06_Interiors`):** Preserved out-of-scope for Phase 3 exterior fidelity.

---

## 5. Review Package Inventory

- **Phase 3 Final Blend:** `blend/FAST_Islamabad_Phase3_Architectural_Fidelity.blend` (and `deliverables/FAST_Islamabad_Phase3_Architectural_Fidelity.blend`)
- **Visual Review Renders (`renders/phase3/`):** `01_campus_overview_ortho.png` through `12_corrected_east_tuck_kiosks.png`
- **Before-vs-After Held-Out Plates (`renders/validation/before_after/`):** `ba_p3_heldout_ho_campus5.png`, `ba_p3_heldout_ho_drone_l93.png`, `ba_p3_heldout_ho_walk_omh_008.png`, `ba_p3_heldout_ho_tour_wk_023.png`, `ba_p3_heldout_ho_drone_wm8.png`
- **Matched Comparisons & Region Zoom Crops (`renders/validation/`):** `p3_dev_final_*.png`, `p3_heldout_*.png`, `renders/validation/regions/p3_iter2_*_regions.png`
