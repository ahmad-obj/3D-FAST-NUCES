# Phase 2 Strategy — Spatial Engineering & Architectural Geometry Refinement

## 1. Baseline Audit Findings
Before modifying geometry, an audit of `main` (`b2350c3`) revealed key structural and engineering gaps:
1. **Path Portability:** `BASE_DIR` was hardcoded to an absolute path in `scripts/core/gis_loader.py` and `scripts/generate_comparisons.py` (fixed via relative repository resolution).
2. **Documentation & Parameter Inconsistency:** `docs/REFERENCE_ATLAS.md` states a 15-bay rhythm for Block A while earlier notes stated 11 bays (`4+3+4`), and `campus_registry.json` (`541.5 m`) disagrees with `gis_loader.py` (`542.61 m`). Real-world bay counts and proportions must be re-measured directly from high-resolution imagery.
3. **Hardcoded Uncalibrated Constants:** Window proportions, floor-to-floor heights, roof parapet heights, dome drum heights, portal widths, and Block D / Relocated Mosque dimensions were estimated visually rather than solved via perspective metrology, camera calibration, or SfM.
4. **Known Visual/Geometric Errors in Baseline Comparisons:**
   - **Block A (`compare_block_a.png`):** Window dimensions are oversized (`2.3x1.85m`), portal opening is too wide/tall (`5.2m`), L1/L2 central bays lack the narrow sidelight rhythm, and the 12-sided dome drum is almost hidden behind an overly tall roof parapet.
   - **Block B (`compare_block_b.png`):** Courtyard ground & L1 are flat wall windows instead of deep recessed arched veranda corridors with jali railings; the 2nd dome drum is partially occluded by the front parapet; L-junction angle/chamfer & spiral stair portico need alignment to `fse-photo-2.webp` + OSM `979951496`.
   - **Block C & Block D (`compare_block_cd.png`):** Block D's height & floor spacing relative to Block C (`~3-4m` too short in baseline render vs `campus-1.webp`), corner tower slit widths, and Block C's open corner loggias & rear/side profiles need multi-view geometric calibration.
   - **Comparison & Validation Rigor:** `generate_comparisons.py` resized renders next to photos without matching camera intrinsics/extrinsics, perspective overlays, silhouette edges, or reprojection residuals.

## 2. Engineering Methodology & Tool Selection
- **Hardware Context:** 12-thread CPU, 7.3 GiB RAM, no CUDA GPU. Heavy neural depth models (e.g., VGGT) are impractical on 7.3 GiB RAM; instead we combine:
  1. **Structure-from-Motion (`pycolmap 4.2.1`):** Incremental SfM on continuous drone pans/orbits (`WM8yPT_qKfY`, `l93s14IYHLQ`, `0WB0LHBI1es`) aligned to verified OSM horizontal footprints (`EPSG:32643`) to recover metric building heights, relative roof elevations, and Block A/B/C spatial offsets.
  2. **Single-View Metrology & Vanishing-Point Rectification (`OpenCV 5.1`):** Homography rectification of front/courtyard elevations (`fsm-photo-3.webp`, `fse-photo-2.webp`, `drone_wm8/frame_020.jpg`, `campus-1.webp`) to measure exact width-to-height ratios, floor-to-floor ratios, bay counts, portal proportions, and dome drum-to-hemisphere ratios.
  3. **Constrained Multi-View Optimization (`SciPy 1.18`):** Jointly solve camera intrinsics/extrinsics (`PnP` + `least_squares`) and uncertain architectural parameters (story heights, setback depths, Block D footprint & height, relocated Mosque dimensions) across multiple independent viewpoints simultaneously.
  4. **Centralized Parametric Schema (`measurements/campus_parameters.json`):** Single source of truth consumed by all Blender building builders (`scripts/buildings/*`) and validated by `scripts/validate_scene.py`.
  5. **QA & Asset Verification:** Headless Blender 5.2 + `/blender-navigator` (`blender-asset-qa/scripts/qa_check.py`, `archviz`, `reference-image-match.md`).

## 3. Execution Sequence
1. **Phase 2.1:** Acquire additional public high-res architectural photos & extract sharp, non-blurred overlapping keyframes from drone/tour videos; separate current (2025–2026) vs historical (2019–2024) references.
2. **Phase 2.2:** Run `pycolmap` SfM on overlapping drone sequences + `OpenCV` planar rectification & vanishing-point metrology on hero facades; solve constrained parameters with `SciPy` and populate `measurements/campus_parameters.json`.
3. **Phase 2.3:** Correct global campus massing (`FAST_Islamabad_Phase2_Massing.blend` intermediate check) using neutral clay/flat architectural massing (interiors disabled).
4. **Phase 2.4–2.5:** Iterative section-by-section refinement (`Anchor 1: Block A` -> `Block B` -> `Block C` -> `Block D + Skybridges` -> `Relocated Mosque + Sports/Site`) using the A–G engineering loop and camera-matched overlays.
5. **Final Gate:** Independent critical review, multi-view validation (`validate_scene.py` + `qa_check.py`), and save `blend/FAST_Islamabad_Phase2_Geometry.blend` + `deliverables/FAST_Islamabad_Phase2_Geometry.blend`.
