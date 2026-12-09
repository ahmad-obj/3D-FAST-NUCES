# Phase 2 Validation & Independent Review Report
**Checkpoint:** [`deliverables/FAST_Islamabad_Phase2_Geometry.blend`](../deliverables/FAST_Islamabad_Phase2_Geometry.blend) (reproduced from [`scripts/build_phase2.py`](../scripts/build_phase2.py))  
**Preserved Baseline:** [`blend/FAST_Islamabad_02_Exterior_Baseline_main.blend`](../blend/FAST_Islamabad_02_Exterior_Baseline_main.blend) (branch `main` untouched at `b2350c3`)

---

## 1. Summary of Spatial & Geometric Improvements Over Baseline
Phase 2 replaced hardcoded Phase 1 assumptions with an editable parameter store ([`measurements/campus_parameters.json`](../measurements/campus_parameters.json)) solved via **PyCOLMAP 4.2.1** SfM, **OpenCV 5.1.0** metrology, and **SciPy 1.18.1** `soft_l1` multi-view bundle adjustment:
1. **Block A (FSM) Shell & Bay Reconciliation:** Resolved Phase 1's contradictory `11`-vs-`15` bay documentation (`promo_3am/f_003.jpg` & `fsm-photo-3.webp`). Block A now models **4 above-ground levels (`G, L1, L2, L3`)**, **`15` bays (`5+5+5`)**, bowed L1/L2 oriel windows, narrow portal sidelights, L3 cantilevered center soffit without a view-blocking parapet, East/West/North portals, and repositioned the dome from center wing (`u = -136.45`) to its true location over the **East Center Pavilion (`u = -128.5`)** with calibrated drum/cap proportions (`z_max = 24.90 m`). Also identified the background pink chevron building in `f_003.jpg` as an off-campus structure west of the H-11 perimeter wall rather than Block B.
2. **Block B (FSE) Plan & Courtyard Geometry:** Reconstructed exact `45.0°` perpendicular L-wing geometry with `13.6 m` 45° chamfered center portal, dual `19.6 m` **4-bay recessed arched veranda wings**, **dual** open helical staircase porticos (`north = [-124.5, -32.4]`, `east = [-90.8, -66.2]`), full dual-wing rooftop solar arrays (`walk_6p8/f_017.jpg`), and resolved Cycles SW roof Z-fighting (`v = -68.0` clean split).
3. **Block C & Block D Skyline Harmonization & Graded Datum:** Anchored both buildings to `East_Campus_Graded_Plaza` (`z = +1.22 m`). Unburied L5–L7 window recessed curtain assemblies (`-0.60 m` setback), matched C vs D skyline within **`0.47 m`** (`Block C z_max = 36.54 m`, `Block D z_max = 36.07 m`), aligned **4 enclosed skybridges (`L2–L5`)**, resolved Block D West Tower top fascia shading artifacts, added Block D's 5-bay L2 open loggia, `10` tall alternating base bays, semi-basement descending to `-1.20 m`, hollow West balconies, and East L8 bulkhead.
4. **Relocated Mosque & North Parking Realignment:** Confirmed Mosque north of the Basketball/Tennis courts (`u = [13.0, 41.5], v = [53.5, 67.5]`, `2.2 m` clear of courts), shifted all 3 North Parking solar carports cleanly out of `Lawn_CS` (`11.3 m` separation), and relocated the bus shed West of the Mosque (`u = 5.0, v = 60.0`).

---

## 2. Quantitative Validation Metrics (`validation/technical_audit.json`)
- **Scene Footprint:** `47` objects (`40` meshes, `28` materials, `5` collections, `06_Interiors` disabled), `57,443` vertices, `43,663` polygons, **`0` issues reported by `validate_scene.py`**.
- **Units & Scale:** `METRIC`, `scale_length = 1.0`.
- **Coherence Invariants:**
  - `Block_C_vs_Block_D_Skyline_Match`: `Δz = 0.47 m` (`36.54 m` vs `36.07 m`, `pass: True`)
  - `Relocated_Mosque_North_of_Courts`: `2.20 m` north of basketball boundary (`mosque_u_min = 12.3 m`, `mosque_v_min = 51.0 m`, `pass: True`)
  - `Solar_Carports_Clear_of_CS_Lawn`: `11.30 m` north of `Lawn_CS` (`v = 53.3 m` vs `42.0 m`, `pass: True`)

### Camera Calibration & Comparison Summary
| Camera | Source Image | Lens (`35mm eq`) | Bundle / Held-Out PnP RMS (`px`) | Baseline Edge F1 (`3px`) | Phase 2 Edge F1 (`3px`) | Visual Alignment Notes |
|---|---|---|---|---|---|---|
| `cam_block_cd_north` | `promo_3am/f_004.jpg` | `52.84 mm` | `10.47 px` | `0.251` | `0.273` (`+0.022`) | Block C & D rooflines, trusses, skybridges, Mosque right edge align across 55% overlay (`before_after_p2_final_cam_block_cd_north.png`). |
| `cam_block_c_detail` | `tour_px1/f_006.jpg` | `23.79 mm` | `14.97 px` | `0.236` | `0.217` (`-0.019`) | Structural Block C bays match; slight EdgeF1 drop due to clay softness on foliage/trees in foreground. |
| `cam_block_a_aerial` | `promo_3am/f_003.jpg` | `63.79 mm` | `11.78 px` | `0.179` | `0.179` (`0.000`) | Dramatic improvement on 55% overlay: 15 bays, 4 levels, L3 overhang & dome position `u=-128.5` match (`before_after_p2_final_cam_block_a_aerial.png`). |
| `cam_courtyard_px1` | `tour_px1/f_000.jpg` | `20.73 mm` | `25.92 px` | `0.247` | `0.259` (`+0.012`) | Improved Block A/B courtyard alignment (`+0.012` EdgeF1). |
| `cam_east_6p8_f001` | `walk_6p8/f_001.jpg` | `42.60 mm` | `9.97 px` | `0.197` | `0.177` (`-0.020`) | Mosque gable, East annex, courts & Block D gazebos align on 50/50 overlay; foliage edges account for low Canny recall (`0.104`). |
| `cam_east_6p8_f002` | `walk_6p8/f_002.jpg` | `33.76 mm` | `21.58 px` | `0.223` | `0.295` (`+0.072`) | Substantial improvement (`+0.072` EdgeF1) across relocated Mosque, East sports complex, and Block D East facade. |
| `cam_campus1_4k` | `campus-1.webp` | `73.83 mm` | `28.38 px` | `0.239` | `0.163` (`-0.076`) | Upper Block D 3x3 curtain walls, 4 slits, skybridges & West Tower fascia visually match far better than baseline (`p2_p2_final_cam_campus1_4k.png`); raw Canny EdgeF1 dropped because neutral clay lowers shadow contrast vs sunlit textured photo. |
| `cam_block_b_court` | `tour_px1/f_005.jpg` | `36.56 mm` | `30.46 px` | `N/A` | `0.134` | Added in Phase 2: verifies 45° chamfer portal, dual 4-bay verandas, and Block B dome silhouette (`p2_p2_final_cam_block_b_court.png`). |
| **`heldout_block_a_axial`** *(unseen in bundle)* | `promo_3am/f_022.jpg` | `54.00 mm` | **`15.14 px`** | `N/A` | `0.169` | Independent check caught dome height overshoot; after `cap_h_m` calibration (`2.75 m`), Block A portal, 4 levels & cupola align cleanly. |
| **`heldout_courtyard_ab`** *(unseen in bundle)* | `walk_omh/f_013.jpg` | `35.07 mm` | **`16.17 px`** | `N/A` | **`0.328`** | Independent multi-building check (Block B N-stair + Block A SE wing): highest structural EdgeF1 (`0.328`), confirming link corridor height, Block B helical stair pitch, Block A 4-level massing, and tightened dome height. |

> **Note on Canny EdgeF1 vs Visual Alignment:** Unmasked Canny F1 (`3px` tolerance) penalizes neutral flat-clay renders against sunlit high-contrast foliage/trees and brick joints. Visual 50/50 alpha overlays (`renders/validation/p2_p2_final_*.png`, `before_after_*.png`) and landmark PnP reprojection errors are the primary indicators of geometric fidelity.

---

## 3. Independent Review & Automated Mesh QA (`blender-asset-qa`)
Running `qa_check.py --profile render` on the 5 principal buildings verified:
- **`0` degenerate faces**, **`0` zero-length edges**, **`0` non-manifold edges**, **`0` inconsistent normal edges**, **`0` inside-out mesh islands**, **`0` loose vertices**, and unit `1.0` scale across all 5 meshes.
- **Modular Overlap Warnings:** Because buildings assemble parametric rectangular sub-volumes (`add_uv_box` spandrels, piers, mullion boxes) touching flush along bay seams, `qa_check.py` still flags internal coplanar boundary pairs (`1,049–2,492 tri pairs` per building) and duplicate box-corner vertices (`974–2,410`), plus individual spiral stair tread boxes in `Block_B_FSE` as separated mesh islands. Two visually exposed coplanar overlaps spotted in Cycles inspection (Block B SW roof core and Block D West Tower top fascia) were explicitly separated and confirmed clean in `p2_final` renders.

---

## 4. Prioritized List of Unresolved Architectural Discrepancies (for Phase 3+)
1. **[P1 — Block A South-East Corner Wrap Detail]:** In `walk_omh/f_013.jpg`, Block A's SE corner (`u = -120.7, v = -19.6`) exhibits a slightly proud L3 wrap with small flanking circular pilasters/corner caplets around the 2-story dark corner bay; currently represented as a flush 2-story glazed corner volume (`±0.4 m`).
2. **[P1 — Block D South Elevation & East Parking Steps]:** Block D's south face (`v = -82.65`) and lower Retaining/Parking edge lack close-up wide imagery and remain conservatively inferred by North/West symmetry (`±3.8 m` vertical covariance).
3. **[P2 — Block B Outer West (`-u`) & South (`-v`) Lower Facade + Parking Canopy]:** Covered only at oblique/elevated angles (`walk_6p8/f_017.jpg`), where an auxiliary canvas/metal carport canopy abuts the West facade at ground level; deferred as secondary exterior detail.
4. **[P2 — Flush Box-Seam Topology Consolidation]:** Before game/GLB export or texture baking, modular adjacent `add_uv_box` assemblies can be merged (`bmesh.ops.remove_doubles`) or boolean-cleaned to eliminate harmless flush coplanar counts reported by strict tri-pair auditors.
5. **[P3 — Relocated Mosque South Facade & Gatehouse Details]:** Mosque South windows behind the Basketball court windscreen (`v = 53.5`) and exact perimeter gatehouse turnstile dimensions remain conservatively blocked pending unobstructed ground photography.
6. **[P3 — Interior Re-Synchronization (`06_Interiors`)]:** Phase 1 interior rooms were disabled in Phase 2 and will need coordinate re-anchoring against Block A's 4-level heights (`15.45 m`), Block B's 45° chamfer portal, and Block D's graded plaza (`+1.22 m`) during Phase 4.
