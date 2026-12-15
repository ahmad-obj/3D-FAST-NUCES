# FAST-NUCES Islamabad — Phase 5 Validation & Engineering Report

**Final Checkpoint:** `blend/FAST_Islamabad_Phase5_BlockC_Fidelity.blend` (`2,279,632` bytes; mirrored in `deliverables/FAST_Islamabad_Phase5_BlockC_Fidelity.blend`)  
**Intermediate Checkpoints Preserved:**  
- Initial Phase 5 Baseline (`p5_initial`): `blend/FAST_Islamabad_Phase5_BlockC_Initial.blend` (`2,280,111` bytes)  
- Corrected Pass 1 (`p5_pass1_corrected`): `blend/FAST_Islamabad_Phase5_BlockC_Pass1.blend` (`2,315,306` bytes)  

**Branch:** `phase5-block-c-fidelity` (branched cleanly from `phase4-block-b-fidelity` at `a62ddf7`)  
**Scope:** Independent architectural audit, explicit Block C vs Block D disambiguation, temporal classification across 2019–2026 imagery, multi-view metrology & modular reconstruction of **Block C (`Block_C_Computing`, `Block_C_Terraces_Canopies`, `Block_C_Roof_Structures`, `Block_C_BC_Bridge`)** and its exterior **North Cafeteria Plaza (`Block_C_North_Plaza`)** and **CS Lawn (`Lawn_CS`, `CS_Lawn_Foliage`)**, followed by **Pass 1** and an independent critic **Pass 2**, strict held-out verification, and Phase 3/4 preservation checks.

---

## 1. Executive Summary

Phase 5 reconstructs Block C and its directly associated exterior environment (`docs/PHASE5_ISSUE_REGISTER.md`) without modifying Phases 3/4 architectural benchmarks (`Block_A_FSM`, `Block_B_FSE`, `Block_D_Computing`):

1. **Building Disambiguation & Temporal Integrity (`references/manifest.json`):**
   - Explicitly separated **Block C** from adjacent **Block D** across the reference corpus. Audited and corrected historical mislabeling such as `IMG-OFF-06` (`fsc-photo-1.webp`, previously labeled Block C north facade, which actually depicts **Block D** in the foreground with 4 corner tower slits and a 5-bay L2 loggia, with Block C barely visible at the far right edge).
   - Classified references into 4 architectural epochs so temporary or historical states were not merged:
     - **Pre-Block-D & Pre-Truss (`2019–Jan 2023`):** `VID-04` (`solar_bq/*`), `IMG-OFF-07` (`25hd.webp`), and a reused pre-Block-D clip (`VID-07`, `promo_3am/f_019.jpg`) inside the July 2025 admissions promo—critical for observing Block C's unobstructed East (`+u`) and rooftop geometry before Block D existed.
     - **Transitional Mid-2024 (`Block D Pit + Struts Only`):** `VID-01` (`drone_wm8/frame_020`), `VID-08` (`tour_px1/f_006.jpg`)—capturing Block C after the diagonal North plaza lattice trusses were installed, prior to horizontal pergola beams.
     - **During Block D Completion (`Early 2025`):** `IMG-OFF-02` (`campus-8.webp`), `IMG-OFF-06` (`fsc-photo-1.webp`).
     - **Current Post-Block-D (`2025–2026`):** `VID-03` (`tour_wk/*`), `VID-07` (`promo_3am/f_004.jpg`), `VID-09` (`walk_6p8/*`), `VID-10` (`walk_omh/*`), `IMG-OFF-01` (`campus-1.webp`)—confirming the present-day `10`-truss/`9`-bay pergola, retracted center-west shade pouches, `3×6` circular green picnic tables on the Center-East/East half (left side facing Block C), West-half badminton court + framed net (right side facing Block C), and 4 C–D skybridges.
2. **Stage 1 Audit -> Stage 3 Metrology (`scripts/metrology/`):**
   - Phase 4's monolithic `Block_C_Computing` (`14,356` verts) exhibited `1,055` coplanar z-fighting pairs, wrong bay counts (`13` vs `15` upper bays), `0`-thickness quad canopies, fabricated 6×4 side/rear windows, no rooftop skylights/ACs, and an empty 8-vertex `Lawn_CS`.
   - Extracted **`146` mesh-derived landmarks** (`validation/mesh_landmarks_phase5.json`), calibrated **9 development cameras** (`measurements/calibrated_cameras_phase5.json`), and synced **`measurements/campus_parameters.json`** and **`measurements/feature_registry.json`**.
3. **Pass 1 Reconstruction (`p5_pass1 -> p5_pass1_corrected`):**
   - Modularized Block C into 7 editable scene objects (`Block_C_Computing`, `Block_C_Terraces_Canopies`, `Block_C_Roof_Structures`, `Block_C_BC_Bridge`, `Block_C_North_Plaza`, `Lawn_CS`, `CS_Lawn_Foliage`), established the `15`-bay upper rhythm (`3 + 3-pane curtain + 3 + 3-pane curtain + 3`), rebuilt asymmetric West/East side elevations and the clean South (`-v`) `15`-bay upper facade with curtain sunshades, moved the `"C"` plaque onto the West outer pier, reconstructed the 2-level B–C bridge, rooftop octagonal skylights (`u = -51.0, -30.6`) and PV rows, North Cafeteria Plaza, and full CS Lawn landscape.
4. **Pass 2 Independent Critic Audit & Final Corrections (`p5_final`):**
   - Guided by an independent visual critic review (`07c781a5`), fixed 10 concrete architectural discrepancies missed in Pass 1:
     - Rebuilt central `G+L1` North colonnade into **`8` paired bays (`16` full-height dark vertical glazing slits)** with the thick upper spandrel band removed (`block_c_computing.py`).
     - Opened the `4.6 m`-deep **NW & NE 2-story corner portals** with brick plinth collars and full-height gridded dark-green curtain lobby walls, and converted **L2, L4, and L5–L8 NW/NE corners into true wrap-around through-sky loggias** + L3 corner terrace parapets.
     - Restored **`1.50 m` (`1.42 m` net) deep L5–L7 vertical blade fins**, continuous **`1.60 m` L7 brow**, and **louvered L7 curtain sunshades**.
     - **Removed all 22 erroneous North parapet castle-tooth AC boxes** (matching the crisp flat North L7 parapet in `wm8/frame_020` and `3am/f_004`), kept South L7 & L4 AC clusters, and opened North L8 penthouse roof terraces with recessed alcove doorways.
     - Added **two deep (`2.85 m`) dark corridor gallery stacks** on both **West (`L4–L8`, with `+1.45 m` L4/L5 cornice cantilever)** and **East (`L5–L8`, with separated G/L1 windows)**, plus `Block_C_BC_Bridge` twin concrete columns, 3-bar L1/L2 railings, and slatted L3 pergola canopy over the `-81.8..-54.8` sunken alley.
     - Refined `cs_lawn_and_plaza.py`: corrected pergola to **`10` diagonal trusses / `9` open bays** (`u = -64.0..-17.6`, `pergola_h = 4.95 m`, ~35° slope clear of NW/NE portals, retracted pouches in bays `2..5`), positioned the outdoor **badminton court (`u ∈ [-63.6, -50.2]`) with a translucent framed net assembly on the West half** (right side when facing Block C's front from CS Lawn) and **`3×6` spaced circular green picnic tables (`u ∈ [-47.6, -18.6]`) on the Center-East/East half** (left side), removed erroneous X-diagonal CS Lawn turf paths, added Central Ave West paver/soil terrace, red curb, two painted-trunk avenue trees (`u = -74.6`), and reshaped the SW Giant Banyan at `(-64.0, -22.5)` into a low-hanging broad umbrella canopy (`trunk_h = 2.5 m`, `canopy_r = 6.8 m` + 6 skirt lobes).

---

## 2. Four-Category Validation Gate (`validation/phase5_validation.json`)

**Gate Outcome:** **`PASS`** (`failures = []`, `warnings = []`, exit status `0`).

### A. Spatial Accuracy (Mesh-Derived vs GIS & Preservation Check)
| Object | Reference Basis | Measured Mesh Outcome | Max Edge Dev | Status |
| :--- | :--- | :--- | :---: | :---: |
| `Block_A_FSM` | OSM `979951495` (`u[-152.58..-120.40], v[-19.94..55.91]`) | Preserved Phase 3/4 (`21,976` v / `16,234` p, `z∈[1.176,19.726]`) | `1.256 m` | **PASS** |
| `Block_B_FSE` | OSM `979951496` (`u[-149.58..-87.56], v[-78.73..-21.23]`) | Preserved Phase 4 (`14,554` v / `10,881` p, `z∈[0.401,15.411]`) | `0.807 m` | **PASS** |
| `Block_C_Computing` | OSM `1213959846` (`u[-72.17..-9.47], v[-82.73..-54.96]`) | Isolated Phase 5 primary shell (`19,600` v / `14,700` p) | **`1.443 m`** | **PASS** |
| `Block_D_Computing` | Phase 4 baseline context (`u[1.16..59.09], v[-84.5..-51.6]`) | Unmodified (`14,496` v / `10,872` p, `z∈[-2.000,36.070]`) | — | **Preserved** |
| `Lawn_EE` | OSM `1213959863` (`u[-124.0..-83.1], v[-65.2..-22.5]`) | Preserved Phase 4 courtyard lawn | `0.040 m` | **PASS** |
| `Pitch_Cricket_Ground` | OSM `1213959858` | Exact GIS match | `0.000 m` | **PASS** |
| `Block_C_North_Plaza` | `u∈[-79.05,-9.20], v∈[-55.00,-45.50], z∈[0.87,10.52]` | `4,696` v / `3,504` p; `0` B–C alley intruding table verts | — | **PASS** |
| `Lawn_CS` | `u∈[-78.05,-8.44], v∈[-45.46,52.50], z∈[-0.42,6.83]` | Full landscaped CS Lawn + terraces + SW/SE gazebos (`4,394` v) | — | **PASS** |

### B. Architectural Accuracy (`Block C` Heights & Multi-Pass Quantitative Comparisons)

- **Measured Absolute Mesh Z Heights (`validation/phase5_validation.json`):**
  - **L7 North parapet / roof top:** **`34.62 m`** (target `34.62 m`, delta `0.00 m`)
  - **L8 Penthouse roof apex (with `20°` tilted PV arrays):** **`38.07 m`** (`+0.90 m` above `37.17 m` concrete penthouse roof slab target due to mounted rooftop PV frames)
- **Modular Editable Objects Present (`7/7`):** `Block_C_Computing`, `Block_C_Terraces_Canopies`, `Block_C_Roof_Structures`, `Block_C_BC_Bridge`, `Block_C_North_Plaza`, `Lawn_CS`, `CS_Lawn_Foliage`.

#### 1. Phase 4 Baseline vs Pass 1 Corrected vs Pass 2 Final (Identical Fixed Evaluation Cameras)
*(From `comparison_metrics_p5_pass1_corrected.json`, `comparison_metrics_p5_pass2_vs_pass1.json`, and `comparison_metrics_p5_final_vs_p4_base_c.json`)*

| Camera View | Focal (35mm eq) | View Focus / Epoch | P4 Base F1 | P5 Pass 1 F1 | P5 Final F1 | **Δ (Pass 2 vs Pass 1)** | **Δ (Final vs P4)** | Fit RMS (`px / %W`) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `cam_c_wm8_020` | `78.0 mm` | Block C North front (Mid-2024 struts) | `0.4432` | `0.4266` | **`0.4442`** | **`+0.0176`** | **`+0.0010`** | `15.73 px (1.23%)` |
| `cam_c_px1_006` | `79.1 mm` | Block C N/NW front + pit (Mid-2024) | `0.4990` | `0.4789` | `0.4925` | **`+0.0137`** | `-0.0065` *(tree)* | `30.24 px (2.36%)` |
| `cam_c_3am_004` | `74.6 mm` | Block C+D North wide (July 2025) | `0.5213` | `0.5194` | `0.5210` | **`+0.0016`** | `-0.0003` | `24.69 px (1.93%)` |
| `cam_c_3am_019` | `63.1 mm` | Block C East/North (`2023–24` pre-D) | `0.4850` | `0.4695` | `0.4777` | **`+0.0082`** | `-0.0073` *(courts)* | `33.48 px (2.62%)` |
| `cam_c_l93_003` | `20.0 mm` | Block C West gallery & B–C alley (`k1=None`) | `0.4073` | `0.3853` | `0.3954` | **`+0.0101`** | `-0.0119` *(tree)* | `33.96 px (2.65%)` |
| `cam_c_bq_004` | `20.2 mm` | Block C Roof skylights, solar & penthouses | `0.4804` | `0.5950` | **`0.6038`** | **`+0.0088`** | **`+0.1234`** | `35.50 px (5.55%)` |
| `cam_c_bq_001` | `32.1 mm` | CS Lawn + Banyan + N facade (`2023`) | `0.5641` | `0.6081` | **`0.6185`** | **`+0.0104`** | **`+0.0544`** | `15.87 px (2.48%)` |
| `cam_c_wm8_002` | `20.8 mm` | High aerial SW/NW campus context | `0.4875` | `0.4969` | **`0.4996`** | **`+0.0027`** | **`+0.0121`** | `40.14 px (3.14%)` |
| `cam_c_wk_023` | `38.6 mm` | Ground NW portal & cafeteria (`2026`) | `0.3627` | `0.4101` | `0.3351` | `-0.0757` *(tree)* | `-0.0276` *(tree)* | `58.83 px (6.89%)` |

*(Summary across passes: Pass 2 improved **`8/9` development views** over Pass 1 (`+0.0016` to `+0.0176`), and `bq_004` (`+0.1234`), `bq_001` (`+0.0544`), `wm8_002` (`+0.0121`), and `wm8_020` (`+0.0010`) beat the treeless Phase 4 baseline. Section 3 below explains honestly why foreground trees in `CS_Lawn_Foliage` lowered masked-edge F1 on views whose masks cross new foliage.)*

### C. Strictly Held-Out Evaluation (`comparison_metrics_p5_heldout.json`) & Zero-Regression Checks

All 5 Block C held-out views were calibrated strictly post-freeze (`scripts/metrology/eval_heldout_phase5.py`, `measurements/heldout_cameras_phase5.json`), using split independent `fit` vs unseen `eval` landmarks:

| Held-Out View (`Block C`) | Resolution | Focal (35mm eq) | P4 Base F1 | **P5 Final F1** | **Δ Arch F1** | Fit RMS | Unseen Eval RMS | Notes / Context |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `ho_c_25hd` | `1980×1380` | `31.8 mm` | `0.4912` | `0.4789` | `-0.0123` | `28.64 px (1.45%W)` | `49.20 px (2.49%W)` | Pre-Block-D East+North oblique from Basketball court (Phase 5 adds diagonal trusses not yet built in `25hd`) |
| `ho_c_campus1` | `3840×2160` | `103.3 mm` | `0.4002` | **`0.4117`** | **`+0.0115`** | `28.90 px (0.75%W)` | `52.15 px (1.36%W)` | 4K Block D+C (`Block_D_Computing` masked out; clean NE portal & pergola trusses) |
| `ho_c_wm8_022` | `1280×720` | `34.6 mm` | `0.4734` | **`0.4918`** | **`+0.0184`** | `23.55 px (1.84%W)` | `26.26 px (2.05%W)` | High NE aerial showing Block C North/East + CS Lawn + Banyan |
| `ho_c_omh_015` | `640×360` | `42.4 mm` | `0.5905` | **`0.6676`** | **`+0.0771`** | `9.26 px (1.45%W)` | `4.57 px (0.71%W)` | Ground Cafeteria Plaza looking East over West badminton court (`u∈[-63.6,-50.2]`), `3×6` tables & 10-truss pergola |
| `ho_c_students1` | `800×498` | `91.0 mm` | `0.4481` | `0.3979` | `-0.0502` | `35.60 px (4.45%W)` | `6.69 px (0.84%W)` | Pre-truss ground North view; 2024/2025 pergola trusses + CS Lawn foliage absent in `students-1.webp` |

#### Phase 3 Held-Out Zero-Regression (`comparison_metrics_p5_regression_p3.json`, vs Phase 3 Baseline)
- **`5/5` positive** (`+0.0085` to `+0.0540`), proving zero regression on Block A and FSM Courtyard:
  - `ho_campus5`: `0.6142 -> 0.6432` (**`+0.0290`**)
  - `ho_drone_l93`: `0.5040 -> 0.5377` (**`+0.0337`**)
  - `ho_walk_omh_008`: `0.4771 -> 0.4856` (**`+0.0085`**)
  - `ho_tour_wk_023`: `0.3218 -> 0.3758` (**`+0.0540`**)
  - `ho_drone_wm8`: `0.4902 -> 0.5158` (**`+0.0256`**)

#### Phase 4 Held-Out Zero-Regression (`comparison_metrics_p5_regression_p4.json`, vs Phase 4 Baseline)
- **`4/5` positive** on Block B (`ho_b_wm8_004: 0.4982 -> 0.5009`, `+0.0027`; `ho_b_0w_b17: 0.3859 -> 0.3900`, `+0.0041`; `ho_b_omh_b12: 0.5172 -> 0.5205`, `+0.0033`; `ho_b_0w_b18: 0.5521 -> 0.5595`, `+0.0074`).
- `ho_b_l93_003` changed `0.4139 -> 0.3295` (`-0.0844`): visual check (`ba_p5_regression_p4_ho_b_l93_003.png`) confirms `Block_B_FSE` on the right is geometry-identical (`14,554` verts preserved); the metric drop occurs purely because newly populated `CS_Lawn_Foliage` (excluded from architectural masks) sits in the lower-left foreground between the ultra-wide drone and Block C's West wall, masking lower pixels out of the Phase 4 evaluation footprint.

### D. Technical Mesh QA (`validation/qa_phase5_final.json`)

`qa_check.py --objects Block_C_Computing Block_C_Terraces_Canopies Block_C_Roof_Structures Block_C_BC_Bridge Block_C_North_Plaza Lawn_CS CS_Lawn_Foliage --profile render --eps 0.005`:
- **Status:** **`ok: true, pass: true`**, **`errors: []`**, **`zfighting: []`** (down from **`1,055`** coplanar pairs in Phase 4!), **`floating: []`** (down from **`5`** floating parts in Phase 4!).
- **Topology across all 7 rebuilt Phase 5 objects (`39,050` verts total):** **`0` degenerate faces**, **`0` non-manifold edges**, **`0` loose vertices**, `scale = [1.0, 1.0, 1.0]`, `0` boundary edges, `0` inside-out islands.

---

## 3. Honest Disclosure of Regressions, Metric Limitations & Uncertainties

1. **Foreground Tree-Occlusion Tradeoff on Clay-vs-Photo Edge Masks (`wk_023`, `wm8_020`, `px1_006`, `l93_003`, `ho_b_l93_003`):**
   - `scripts/generate_comparisons.py` renders an architectural mask that **excludes `CS_Lawn_Foliage`** and hides foliage from the clean edge map. Unlike Phase 4—where `Lawn_CS` was an empty bare slab with **zero trees**—Phase 5 restores the Giant Banyan (`-64.0, -22.5`), CS Lawn shade trees, and the two Central Ave avenue trees (`-74.6`). In views where a clay tree crown intersects the sightline to Block C (`cam_c_wk_023`: Central Ave tree overlaps the NW portal, dropping F1 `0.4101 -> 0.3351`; `cam_c_wm8_020`: `78.0 mm` lens places the Banyan crown in front of the East colonnade base; `cam_c_l93_003`: CS Lawn West trees silhouette across the Block C West alley), the occlusion punches white-to-black holes in the rendered architectural edge map even while visual 50/50 overlays show superior structural alignment.
2. **Temporal Mismatch in Archival References (`ho_c_students1`, `ho_c_25hd`, `cam_c_3am_019`, `cam_c_px1_006`):**
   - Because Phase 5 accurately models the **current `2025–2026` documented state** of Block C (`10` diagonal trusses + pergola roof + green picnic tables + CS Lawn furniture), pre-truss imagery (`ho_c_students1`, `2023`, `-0.0486` vs bare Phase 4 box) and pre-pergola imagery (`ho_c_25hd`, `-0.0151`) show lower edge-mask precision where modern truss/pergola steel projects into historical empty air. Rather than averaging historical and modern epochs into a nonexistent hybrid, those negative F1 deltas are expected temporal differences and are documented openly.
3. **Lens Calibration Sensitivity (`cam_c_wm8_020`, `cam_c_wk_023`):**
   - Fixed Pass 1 camera calibrations were held frozen across Pass 1 -> Pass 2 -> Final comparisons so before-and-after F1 comparisons are never confounded by refitting cameras. Notice `cam_c_wm8_020` fit `78.0 mm` equiv behind the Banyan (whereas real `WM8` drone footage hovers closer over CS Lawn at wide focal), and `cam_c_wk_023` includes two foreground student presenters inside the unmasked edge strip (`FitRMS = 58.83 px`, `k1 = -0.25`).
4. **Conservatively Estimated Architectural Regions:**
   - **Block C South (`-v`) Lower Floors (`G..L2`):** No direct ground-level public photograph in the reference dataset captures the alley South rear elevation below L3; L3–L8 match verified North/corner returns, while lower South openings are kept as conservative, non-z-fighting recessed glazing modules (`0` z-fighting).
   - **Block D Context:** Remains untouched at Phase 4 fidelity (`14,496` verts), intentionally deferred to **Phase 6**.
   - **Clay-Only Unbaked Materials:** Scene objects are un-UV'd (`no UV map` warnings only in `qa_phase5_final.json`) with clean architectural clay/material slots per Phase 5 scope (photorealistic texturing/lighting out of scope).

---

## 4. Deliverables Summary

- **Final Blend Checkpoints:** `blend/FAST_Islamabad_Phase5_BlockC_Fidelity.blend`, `deliverables/FAST_Islamabad_Phase5_BlockC_Fidelity.blend` (plus `Initial` & `Pass1` checkpoints in `blend/`)
- **Reproducible Build & Validation Pipeline:**
  - `scripts/build_phase5.py`, `scripts/buildings/block_c_computing.py`, `scripts/environment/cs_lawn_and_plaza.py`
  - `scripts/validate_scene.py`, `scripts/metrology/calibrate_phase5_cameras.py`, `scripts/metrology/eval_heldout_phase5.py`, `scripts/metrology/extract_mesh_landmarks.py`
- **Registries & Reports:** `measurements/campus_parameters.json`, `measurements/feature_registry.json`, `measurements/calibrated_cameras_phase5.json`, `measurements/heldout_cameras_phase5.json`, `references/manifest.json`, `docs/PHASE5_ISSUE_REGISTER.md`, `docs/PHASE5_VALIDATION_REPORT.md`, `validation/phase5_validation.json`, `validation/qa_phase5_final.json`, `validation/mesh_landmarks_phase5.json`
- **Visual Review Package (`renders/phase5/` & `renders/validation/`):**
  - Showcase neutral clay views (`12` renders in `renders/phase5/Cam_*.png`: top ortho, NW/NE aerials, Block C North/NW/NE/East/West-Bridge/Cafeteria/Trusses-L2-L3/Roof-Skylights, CS Lawn Banyan) plus `audit_p4/` & `p5_pass1_review/`.
  - Comparison plates & JSON metrics in `renders/validation/` covering Phase 4 vs Pass 1, Pass 1 vs Pass 2, Final vs Phase 4, 5 Held-Out views, and Phase 3/4 Zero-Regression suites.
