# FAST-NUCES Islamabad — Phase 4 Validation & Engineering Report

**Checkpoint:** `blend/FAST_Islamabad_Phase4_BlockB_Fidelity.blend` (`1,793,865` bytes; mirrored in `deliverables/FAST_Islamabad_Phase4_BlockB_Fidelity.blend`)  
**Branch:** `phase4-block-b-fidelity` (isolated from Phase 3 checkpoint `11859e6` on `phase3-architectural-fidelity`)  
**Scope:** Independent architectural audit, multi-view geometric reconstruction, **two mandatory correction passes (Pass 1 & Pass 2)**, front-garden/courtyard reconstruction (`Block_B_Courtyard`, `Block_B_Courtyard_Foliage`, `Lawn_EE`), and full verification of **Block B (`Block_B_FSE`)** with zero regression on **Block A (`Block_A_FSM`)**.

---

## 1. Executive Summary

Phase 4 elevates Block B and its front courtyard garden to match or exceed the Phase 3 Block A architectural benchmark (`docs/PHASE4_ISSUE_REGISTER.md`):

- **Phase 4.0 Audit -> Metrology & Evidence Extraction (`4.1–4.2`):** Audited Phase 3 `Block_B_FSE` visually (`renders/phase4/audit_p3/*.png`), via `qa_check.py` (`1,049` z-fighting pairs and ~80 floating helical stair islands in Phase 3), and via bundle adjustment (`scripts/metrology/solve_block_b_bundle.py`). Calibrated **12 Block B development cameras** (`measurements/calibrated_cameras_phase4.json`) and **110 mesh-derived 3D landmarks** (`validation/mesh_landmarks_phase4.json`) updating `measurements/campus_parameters.json` and `measurements/feature_registry.json`.
- **Pass 1 Reconstruction & Corrections (`p4_pass1` -> `p4_pass1_corrected`):**
  - Rebuilt modular Block B child hierarchy: `Block_B_FSE` (structural core inset `0.65 m` behind true outer `-u`/`-v`/`+u`/`+v` facades, `[3.95, 5.40, 3.95] | col | [4.30]` wing rhythm, `L1+L2` dark-glass corner wraps + `4` corner domelets, enclosed wing end bays past stair porticos, erroneous West carport removed), `Block_B_Stair_North` & `Block_B_Stair_East` (smooth-soffit cantilevered helical stair ribbons without bogus portico roof domelets), `Block_B_Dome` (`12`-sided windowed turquoise drum + diamond cupola), `Block_B_Roof_Structures` (elevated solar PV sheds, AC condensers, tanks), plus curved teal `A–B` canopy and covered 2-level `B–C` skybridge context.
  - Rebuilt the full Block B front courtyard (`scripts/environment/ee_courtyard.py`): `Block_B_Courtyard`, `Block_B_Courtyard_Foliage`, and full-footprint `Lawn_EE` (`u ∈ [-124.0, -83.1], v ∈ [-65.2, -22.5]`), featuring the axis-aligned notched-corner turquoise fountain at `(-107.2, -49.2)`, axial walkways, red-brick-bordered lawn quadrants, 3-ring brick planter + Araucaria pine at `(-94.0, -34.5)`, benches, rosebeds, and clipped hedges.
  - Fixed camera calibrations (`cam_b_fse2`, `cam_b_west_04`, `cam_b_solar_008`, `cam_b_0w_b15`) and constrained `min_cam_z`/`max_cam_z` bounds in `scripts/metrology/calibrate_phase4_cameras.py`.
- **Pass 2 Mandatory Substantial Correction Pass (`p4_final`):**
  - Overhauled `_add_chamfer_portal` (`scripts/buildings/block_b_fse.py`): `4.05 m` wide glazed curtain storefront (`2×4` mullions, double doors, FAST emblem) in a `0.48 m` turquoise mosaic portal surround + segmental lintel (replacing Pass 1's tall dark gothic-arch artifact), **3 stacked white stone jali panels in turquoise trim per cheek** + horizontal jali transom, **2 turquoise mosaic horizontal cheek bands**, raised `"B"` plaque, turquoise-inset chamfer column pedestals, and **4-level wrap-around white marble portal landing**.
  - Opened spiral stair portico side frames completely (`add_helical_stair_ribbon` in `scripts/core/arch_primitives.py`), raised portico crown parapets `+0.42 m` with `3` pier turquoise bands + dentils, increased helical flights to `30` steps, and inset/radially oriented `0.042 m` balusters `6 cm` inside the slab rim.
  - Added bronze central mullions on Wing Bay 2 (`G/L1`), deeper `0.34 m` projecting charcoal L2 mashrabiya lattice boxes (`4/5` subdivisions) with sills/hoods, corrected North End Wall (`+v`) span `u ∈ [-146.3, -131.1]` clear of `NE_NORTH` wrap, upgraded `add_block_b_dome` (12 tall framed windows + sills, stepped white collars, smooth bulbous-ogive cupola, lotus finial), replaced the chunky SW roof block with a slender open-post octagonal mushroom gazebo `(-136.5, -75.0, r=2.05 m)`, extended SW PV canopies, and added `3 SW + 2 North` blue water tanks.
  - Refined `ee_courtyard.py`: sleek tapered 3-tier fountain bowls, `2.25 m` Victorian lanterns, `4+4` red terracotta flowerpots + stair corner pots, rose clusters, tapered boxwood hedges, and cleared topiaries out of bench walkways.
  - **Post-Pass 2 Validation Catch & Fix:** `validate_scene.py --phase 4` detected `368` tangent-flipped corbel vertices on `-u` (`+80.09 m`) and `+v` (`+113.08 m`); fixed local centered offsets in `add_corbel_brackets` calls (`block_b_fse.py`), restoring West and East courtyard soffit corbels and reducing `Block_B_FSE` GIS max edge deviation from `191.813 m` to **`0.807 m` (`PASS`)**. All downstream renders, comparisons, QA, and validation suites were re-executed cleanly after this final edit.

---

## 2. Four-Category Validation Gate (`validation/phase4_validation.json`)

**Gate Outcome:** **`PASS`** (`0` failures, `0` warnings).

### A. Spatial Accuracy (Mesh-Derived vs GIS)
| Object / Check | Expected Basis | Measured Mesh Outcome | Max Edge Dev | Status |
| :--- | :--- | :--- | :---: | :---: |
| `Block_A_FSM` | OSM `979951495` (`[-152.58..-120.40, -19.94..55.91]`) | Preserved Phase 3 shell | `1.256 m` | **PASS** |
| `Block_B_FSE` | OSM `979951496` (`[-149.58..-87.56, -78.73..-21.23]`) | Erroneous West carport removed; stairexts & wraps | **`0.807 m`** | **PASS** |
| `Block_C_Computing` | OSM `1213959846` (+9.6 m N Plaza & Pergola) | Unchanged Phase 3 corrected envelope (`0` B–C alley tables) | `9.659 m` | **PASS** |
| `Lawn_EE` | Verified Courtyard-EE grass footprint (`[-124.0..-83.1, -65.2..-22.5]`) | Full 4-quadrant lawn beds (`1,220` verts) | **`0.040 m`** | **PASS** |
| `Pitch_Cricket_Ground` | OSM `1213959858` | Exact GIS match | `0.000 m` | **PASS** |
| `Block_B_Courtyard` | `u ∈ [-123.9, -83.12], v ∈ [-65.04, -18.3]` | Covers full plaza, walkways, circular brick planter | — | **PASS** |

### B. Architectural Accuracy (`Block B` Datum Heights & Pass 1 -> Pass 2 -> Phase 3 vs Phase 4 Gains)

- **Measured Mesh Heights Above `z_g0` (`2.751 m`):**
  - Wing cornice top: **`12.660 m`** (target `12.600 m` + `0.06 m` proud cap)
  - Central Dome apex: **`20.410 m`** (calibrated target **`20.400 ± 0.40 m`**)
  - Roof structures top (`PV / tanks`): **`14.640 m`**
- **Modular Editable Objects Present (`7/7`):** `Block_B_FSE`, `Block_B_Stair_North`, `Block_B_Stair_East`, `Block_B_Dome`, `Block_B_Roof_Structures`, `Block_B_Courtyard`, `Block_B_Courtyard_Foliage`.

#### Phase 3 Baseline vs Phase 4 Final (`comparison_metrics_p4_vs_p3.json`, identical Phase 4 cameras)
| Camera View | Focus | Phase 3 Arch F1 | Phase 4 Arch F1 | **Δ Arch F1** | Fit RMS | Unseen RMS |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `cam_b_fse2` | 4K wide Block B courtyard & wings | `0.3789` | **`0.4067`** | **`+0.0278`** | `80.5 px (2.10%W)` | `218.1 px (5.68%W)` |
| `cam_b_px1_005` | Chamfer portal, verandas, fountain | `0.3005` | **`0.4019`** | **`+0.1014`** | `20.9 px (1.64%W)` | `27.0 px (2.11%W)` |
| `cam_b_3am_010` | Full U-wing courtyard + both spiral stairs | `0.3931` | **`0.4876`** | **`+0.0945`** | `14.3 px (1.12%W)` | `26.7 px (2.09%W)` |
| `cam_b_6p8_009` | Stepped brick pine circle + spiral stairs | `0.4144` | **`0.5020`** | **`+0.0876`** | `12.7 px (1.49%W)` | `21.5 px (2.52%W)` |
| `cam_b_0w_028` | High drone oblique courtyard & N stair | `0.4691` | **`0.5299`** | **`+0.0608`** | `28.1 px (4.40%W)` | `67.1 px (10.49%W)` |
| `cam_b_omh_010` | Low-angle North stair & garden path | `0.3966` | **`0.5219`** | **`+0.1253`** | `9.4 px (1.47%W)` | `16.1 px (2.51%W)` |

#### Pass 1 Corrected vs Pass 2 Final (`comparison_metrics_p4_final.json`, 12 dev views)
- Key Pass 2 edge F1 improvements over Pass 1 (`delta_arch_f1`): `cam_b_west_04` (`0.0891 -> 0.1334`, **`+0.0443`**), `cam_b_p2_solar_007` (`0.4341 -> 0.4749`, **`+0.0408`**), `cam_b_px1_005` (`0.3730 -> 0.4019`, **`+0.0289`**), `cam_b_solar_008` (`0.5054 -> 0.5308`, **`+0.0254`**), `cam_b_3am_010` (`0.4705 -> 0.4876`, **`+0.0171`**), `cam_b_fse2` (`0.3999 -> 0.4067`, **`+0.0068`**), `cam_b_0w_b15` (`0.4541 -> 0.4587`, **`+0.0046`**). *(Pass 2 newly calibrated closeups & low angles: `cam_b_p2_omh_011` `F1=0.2845`, `FitRMS=12.75 px`, `UnseenRMS=12.11 px`; `cam_b_p2_0w_011` `F1=0.4160`.)*

### C. Strictly Held-Out Evaluation (`comparison_metrics_p4_heldout.json`) & Phase 3 Zero-Regression (`comparison_metrics_p4_regression_p3.json`)

All 5 Block B held-out views were kept completely separate from geometry modeling and calibrated strictly against frozen post-edit mesh vertices (`scripts/metrology/eval_heldout_phase4.py`):

| Held-Out View (`Block B`) | Focal (35mm eq) | Arch F1 (Masked) | Fit RMS | Unseen Eval RMS | Notes |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `ho_b_wm8_004` | `33.2 mm` | **`0.4982`** | `20.46 px (1.60%W)` | `32.30 px (2.52%W)` | Drone full courtyard/wings/dome (`B_Dome_apex 3.4 px`) |
| `ho_b_0w_b17` | `69.9 mm` | **`0.3859`** | `6.38 px (1.00%W)` | `46.70 px (7.30%W)` | Telephoto portal, fountain & triangular beds (`B_Fount_Rim_NE 7.7 px`) |
| `ho_b_omh_b12` | `29.1 mm` | **`0.5172`** | `24.16 px (3.77%W)` | `28.13 px (4.40%W)` | Oblique North Stair portico & A–B transition |
| `ho_b_l93_003` | `12.7 mm` | **`0.4158`** | `58.71 px (4.59%W)` | `103.86 px (8.11%W)` | Ultra-wide Block C + B East stair (`Block C` Phase 2 silhouette & tree occlusion) |
| `ho_b_0w_b18` | `73.7 mm` | **`0.5521`** | `14.24 px (2.23%W)` | `16.46 px (2.57%W)` | Drone South-to-North wide context across Block A + Block B (`B_Domelet_N 7.6 px`) |

**Phase 3 Zero-Regression Check (`Block A` & Campus Held-Out Views vs Phase 3 Baseline):**
| Phase 3 Held-Out View | Phase 3 Arch F1 | Phase 4 Arch F1 | **Δ Arch F1** |
| :--- | :---: | :---: | :---: |
| `ho_campus5` | `0.6142` | **`0.6296`** | **`+0.0154`** |
| `ho_drone_l93` | `0.5040` | **`0.5164`** | **`+0.0124`** |
| `ho_walk_omh_008` | `0.4771` | **`0.4777`** | `+0.0006` |
| `ho_tour_wk_023` | `0.3296` | **`0.3290`** | `-0.0006` |
| `ho_drone_wm8` | `0.4902` | **`0.5013`** | **`+0.0111`** |

### D. Technical Mesh Quality (`validation/qa_phase4_final.json` & `validation/phase4_validation.json`)

`qa_check.py --objects Block_B_FSE Block_B_Stair_North Block_B_Stair_East Block_B_Dome Block_B_Roof_Structures Block_B_Courtyard Block_B_Courtyard_Foliage Lawn_EE --profile render --eps 0.005`:
- **Status:** **`ok: true, pass: true`**, `errors: []`, `zfighting: []` (down from `1,049` pairs in Phase 3!), `floating: []` (down from ~80 stair tread islands in Phase 3!).
- **Mesh Topology (`Block_B_*` + `Lawn_EE` + Phase 3 `Block_A_*` / `FSM_*` / `Pitch_*` / `Court_*`):**
  - `Block_B_FSE`: `14,554` verts, `10,881` polys, **`0` degenerate, `0` non-manifold, `0` loose**
  - `Block_B_Stair_North` / `East`: `2,496` verts / `2,046` polys each (**`0` degen, `0` non-man, `0` loose**)
  - `Block_B_Dome`: `11,560` verts, `8,815` polys (**`0` degen, `0` non-man, `0` loose**)
  - `Block_B_Roof_Structures`: `2,977` verts, `2,197` polys (**`0` degen, `0` non-man, `0` loose**)
  - `Block_B_Courtyard`: `2,560` verts, `2,006` polys (**`0` degen, `0` non-man, `0` loose**)
  - `Block_B_Courtyard_Foliage`: `1,468` verts, `970` polys (**`0` degen, `0` non-man, `0` loose**)
  - `Lawn_EE`: `1,220` verts, `1,218` polys (**`0` degen, `0` non-man, `0` loose**)

---

## 3. Honest Remaining Limitations

1. **Adjacent `Block_C_Computing` Silhouette (`ho_b_l93_003`, `cam_b_west_04`):** Oblique courtyard/west shots containing `Block_C_Computing` still show Phase 2's simplified Block C wing and West penthouse shell (`ho_b_l93_003` UnseenRMS `103.86 px` amplified by ultra-wide `12.7 mm` lens distortion and a foreground bush). Preserved out-of-scope so Phase 4 isolates Block B.
2. **Outer West (`-u`) & Lower South (`-v`) Service Elevations (`Estimated`):** Partially tree-occluded lower bays rely on verified modular bay pitch aligned with observed L2 mashrabiya boxes, corner glass wraps, and parapet cornices.
3. **Clay Materiality & Proxy Foliage (`Scoped Out`):** No UV maps or PBR photorealistic shaders (`qa_check.py` non-fatal UV/unused-material warnings); foliage/furniture remain clean clay proxies for geometric inspection.

---

## 4. Deliverables & Review Package Inventory

- **Main & Mirrored Checkpoints:** `blend/FAST_Islamabad_Phase4_BlockB_Fidelity.blend`, `deliverables/FAST_Islamabad_Phase4_BlockB_Fidelity.blend`
- **Showcase Clay Renders (`renders/phase4/`):** `Cam_Ortho_Top.png`, `Cam_Aerial_NW.png`, `Cam_Aerial_NE.png`, `Cam_BlockA_Front.png`, `Cam_BlockB_Courtyard.png`, `Cam_BlockB_Front_Garden.png`, `Cam_BlockB_Stair_North.png`, `Cam_BlockB_Stair_East.png`, `Cam_BlockB_Dome_Roof.png`, `Cam_BlockB_West_South.png`, `Cam_BlockB_BC_Bridge.png`, `Cam_BlockC_Cafeteria.png`
- **Before-vs-After Plates (`renders/validation/before_after/`):**
  - Phase 3 vs Phase 4 Block B: `ba_p4_vs_p3_cam_b_*.png` (`6` views)
  - Pass 1 vs Pass 2 Block B: `pass1_vs_pass2/ba_p4_final_cam_b_*.png` (`9` shared views)
  - Phase 3 Zero-Regression: `ba_p4_regression_p3_*.png` (`5` views)
- **Camera-Matched & Region Zoom Plates (`renders/validation/`):** `p4_final_*.png`, `p4_heldout_*.png`, `p4_regression_p3_*.png`, `renders/validation/regions/p4_final_*_regions.png`
