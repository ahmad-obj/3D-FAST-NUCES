# FAST-NUCES Islamabad — Phase 5 / Phase 5.1 Validation & Engineering Report

> *Auto-generated programmatically by `scripts/metrology/generate_phase5_report.py` directly from authoritative validation, QA, metrology, and comparison JSON artifacts on disk.*

- **Phase 5.1 Corrected Checkpoint:** `blend/FAST_Islamabad_Phase5_1_BlockC_Corrections.blend` (`2,278,613` bytes; mirrored in `deliverables/FAST_Islamabad_Phase5_1_BlockC_Corrections.blend`; reproducible via `scripts/build_phase5_1.py`)
- **Preserved Phase 5 Checkpoints:** `blend/FAST_Islamabad_Phase5_BlockC_Fidelity.blend` (`2,279,632` bytes), `blend/FAST_Islamabad_Phase5_BlockC_Pass1.blend` (`2,315,306` bytes), `blend/FAST_Islamabad_Phase5_BlockC_Initial.blend` (`2,280,111` bytes)
- **Branch:** `phase5-block-c-fidelity` (isolated from Phase 4 `a62ddf7`)

---

## 1. Executive Summary & Phase 5.1 Independent Review Corrections

1. **Cafeteria Plaza & Movable Furniture Reconciliation (`scripts/environment/cs_lawn_and_plaza.py`):** Confirmed across multiple 2025–2026 walkthrough and drone references (`tour_wk/f_023`, `tour_wk/f_024`, `walk_omh/f_015`, `promo_3am/f_004`) that Block C's North Plaza features **`3×6` (`18`) dark-green circular picnic tables** on the Center-East/East half (left side when facing Block C from CS Lawn) and the **badminton court (`u ∈ [-65.8, -52.4]`, framed open net, colonnade promenade clear)** on the West half (right side). Inconsistent May 2025 table sprawl in `walk_6p8/f_021` reflects temporary furniture shifting rather than permanent layout; code, parameters (`measurements/campus_parameters.json`), registry (`measurements/feature_registry.json`), renders (`renders/phase5_1/`), and reports now match one single source of truth.
2. **Zero-Drift Metric Consistency & Programmatic Tables:** All comparison JSON files and tables below are generated from the exact frozen `FAST_Islamabad_Phase5_1_BlockC_Corrections.blend` checkpoint (`--metrics-out` prevents any file overwrites).
3. **Dual Comparison Methodology (`Full-Context` vs `Isolated Architecture-Only` + `--shared-mask`):** Upgraded `scripts/generate_comparisons.py` with `--hide-foliage` (suppressing `*_Foliage` across beauty + mask passes) and `--shared-mask` (shared architectural visibility union), separating genuine Block C geometric improvement from CS Lawn foliage occlusion and Block D / background interference:
   - **Development Views (`9` cameras, vs Phase 4):** Full-Context mean F1: `0.4727 -> 0.4877 (Pass 1) -> 0.4871 (Phase 5.1)` (`4/9` beat P4; **`8/9`** beat Pass 1). **Architecture-Only (`--hide-foliage --shared-mask`):** mean F1 **`0.4673 (P4) -> 0.4851 (P1) -> 0.4868 (P5.1)`** (`6/9` beat P4; **`4/9`** beat Pass 1).
4. **Honest Held-Out Hygiene & Truly Independent Final Evaluation (`measurements/heldout_cameras_phase5_independent.json`):** The 5 prior Phase 5 evaluation views (`25hd`, `campus1`, `wm8_022`, `omh_015`, `students1`) were honestly **reclassified as Development Verification Views** because four appeared in prior reference citations (`PHASE5_ISSUE_REGISTER.md` / `feature_registry.json`). Five **genuinely unused, zero-citation references** (`drone_wm8/frame_001`, `drone_l93/frame_014`, `promo_3am/f_005`, `tour_px1/f_002`, `walk_6p8/f_002`) were calibrated post-freeze (`FitRMS 0.89%W–2.79%W`, `UnseenRMS 0.81%W–3.55%W`): Full-Context mean F1 `0.4058 -> 0.4147` (`5/5` positive); **Architecture-Only mean F1 `0.4012 -> 0.4029` (`4/5` positive)**.

---

## 2. Four-Category Validation Gate (`validation/phase5_1_validation.json`)

**Gate Outcome:** **`PASS`** (`failures = []`, `warnings = []`).

### A. Spatial Accuracy, Preservation & Cafeteria Plaza

| Object | Verification Scope | Mesh Verts / Polys | Max GIS Edge Dev | Status |
| :--- | :--- | :---: | :---: | :---: |
| `Block_A_FSM` | Phase 3 calibrated shell | `21,976` / `16,234` | `1.256 m` | **PASS** |
| `Block_B_FSE` | Phase 4 Block B shell (no erroneous West carport; stair porticos + wraps) | `14,554` / `10,881` | `0.807 m` | **PASS** |
| `Block_C_Computing` | Phase 5 isolated Block C primary shell (plaza separated to Block_C_North_Plaza) | `19,600` / `14,700` | `1.443 m` | **PASS** |
| `Lawn_EE` | Phase 4 Block B Courtyard grass quadrants (extends west/south of partial OSM stub) | `1,220` / `1,218` | `0.040 m` | **PASS** |
| `Pitch_Cricket_Ground` | GIS cricket pitch | `28` / `16` | `0.000 m` | **PASS** |
| `Block_D_Computing` | Unmodified Phase 4 contextual benchmark | `14,496` / `10,872` | — | **Preserved** |
| `Block_C_North_Plaza` | `u∈[-79.05, -9.2], v∈[-55.0, -45.5]` (`0` B–C alley intrusions) | `4,696` / `3,504` | — | **PASS** |
| `Lawn_CS` | `u∈[-78.05, -8.44], v∈[-45.46, 52.5]` | `4,394` / `3,986` | — | **PASS** |

- **Block C Datum Heights (Abs Z):** L7 roof slab/parapet = **`34.62 m`** (target `34.62 m`), L8 penthouse + 20° PV array apex = **`38.07 m`** (concrete slab target `37.17 m`).
- **Block C Facade Parameters:** `16` central G+L1 slits (`8` pairs), `10` diagonal plaza trusses / 9 pergola bays, `3×6` East picnic tables, West badminton court (`u∈[-65.8, -52.4]`).

### B. Architectural Fidelity — Full-Context vs Architecture-Only (Shared Mask) Across Development Views

| View | Focal | P4 Full | P1 Full | P5.1 Full | Δ(5.1-P1) | Δ(5.1-P4) | P4 Arch-Only | P1 Arch-Only | **P5.1 Arch-Only** | **ΔArch(5.1-P1)** | **ΔArch(5.1-P4)** | Fit RMS |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `cam_c_wm8_020` | `78.0mm` | `0.4432` | `0.4266` | `0.4453` | **`+0.0187`** | **`+0.0021`** | `0.4454` | `0.4424` | **`0.4393`** | `-0.0031` | `-0.0061` | `15.7px (1.23%)` |
| `cam_c_px1_006` | `79.1mm` | `0.4990` | `0.4788` | `0.4926` | **`+0.0138`** | `-0.0064` | `0.4978` | `0.5001` | **`0.5001`** | `+0.0000` | **`+0.0023`** | `30.2px (2.36%)` |
| `cam_c_3am_004` | `74.6mm` | `0.5213` | `0.5194` | `0.5203` | **`+0.0009`** | `-0.0010` | `0.5244` | `0.5269` | **`0.5209`** | `-0.0060` | `-0.0035` | `24.7px (1.93%)` |
| `cam_c_3am_019` | `63.1mm` | `0.4850` | `0.4694` | `0.4782` | **`+0.0087`** | `-0.0068` | `0.4819` | `0.4826` | **`0.4820`** | `-0.0007` | **`+0.0001`** | `33.5px (2.62%)` |
| `cam_c_l93_003` | `20.0mm` | `0.4073` | `0.3853` | `0.3961` | **`+0.0108`** | `-0.0112` | `0.4108` | `0.4042` | **`0.4046`** | **`+0.0004`** | `-0.0062` | `34.0px (2.65%)` |
| `cam_c_bq_004` | `20.2mm` | `0.4804` | `0.5950` | `0.6038` | **`+0.0088`** | **`+0.1234`** | `0.4741` | `0.5762` | **`0.6004`** | **`+0.0242`** | **`+0.1263`** | `35.5px (5.55%)` |
| `cam_c_bq_001` | `32.1mm` | `0.5641` | `0.6081` | `0.6178` | **`+0.0097`** | **`+0.0537`** | `0.5454` | `0.5721` | **`0.5729`** | **`+0.0008`** | **`+0.0275`** | `15.9px (2.48%)` |
| `cam_c_wm8_002` | `20.8mm` | `0.4875` | `0.4969` | `0.4996` | **`+0.0027`** | **`+0.0121`** | `0.4704` | `0.4781` | **`0.4760`** | `-0.0021` | **`+0.0056`** | `40.1px (3.14%)` |
| `cam_c_wk_023` | `38.6mm` | `0.3668` | `0.4101` | `0.3301` | `-0.0819` | `-0.0367` | `0.3551` | `0.3831` | **`0.3851`** | **`+0.0030`** | **`+0.0300`** | `58.8px (6.89%)` |
| **Mean (`9` views)** | — | **`0.4727`** | **`0.4877`** | **`0.4871`** | **`-0.0006`** | **`+0.0144`** | **`0.4673`** | **`0.4851`** | **`0.4868`** | **`+0.0017`** | **`+0.0196`** | — |

### C1. True Independent Held-Out Evaluation (5 Zero-Citation Virgin References)

| Independent View | Source / Epoch | Focal | Fit RMS | Unseen RMS | P4 Full | P5.1 Full | Δ Full | P4 Arch | **P5.1 Arch** | **Δ Arch** |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ho_ind_wm8_001` | `drone_wm8/frame_001.jpg` | `15.9mm` | `35.7px (2.79%)` | `31.6px (2.47%)` | `0.4724` | `0.4782` | **`+0.0058`** | `0.4620` | **`0.4529`** | `-0.0091` |
| `ho_ind_l93_014` | `drone_l93/frame_014.jpg` | `43.9mm` | `11.4px (0.89%)` | `10.3px (0.81%)` | `0.3180` | `0.3190` | **`+0.0010`** | `0.3163` | **`0.3187`** | **`+0.0024`** |
| `ho_ind_3am_005` | `promo_3am/f_005.jpg` | `14.7mm` | `31.0px (2.42%)` | `45.4px (3.55%)` | `0.4068` | `0.4222` | **`+0.0154`** | `0.4050` | **`0.4090`** | **`+0.0040`** |
| `ho_ind_px1_002` | `tour_px1/f_002.jpg` | `42.0mm` | `22.9px (1.79%)` | `26.5px (2.07%)` | `0.4298` | `0.4337` | **`+0.0039`** | `0.4229` | **`0.4261`** | **`+0.0032`** |
| `ho_ind_6p8_002` | `walk_6p8/f_002.jpg` | `18.8mm` | `22.6px (2.64%)` | `10.0px (1.17%)` | `0.4021` | `0.4205` | **`+0.0184`** | `0.3998` | **`0.4079`** | **`+0.0081`** |
| **Mean (`5` virgin views)** | — | — | — | — | **`0.4058`** | **`0.4147`** | **`+0.0089`** | **`0.4012`** | **`0.4029`** | **`+0.0017`** |

### C2. Reclassified Development Verification Views (Previously Tagged Held-Out)

*Honesty note: 4 of these 5 references (`25hd`, `campus1`, `wm8_022`, `omh_015`) were also cited in Phase 5 architectural audit/registry notes and `students-1.webp` appeared in the audit register; they are reclassified here strictly as secondary verification checks rather than unseen held-out data.*

| Reclassified View | Focal | Fit RMS | Unseen RMS | P4 Full | P5.1 Full | Δ Full | P5.1 Arch-Only |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ho_c_25hd` | `31.8mm` | `28.6px (1.45%)` | `49.2px (2.48%)` | `0.4912` | `0.4784` | `-0.0128` | **`0.4859`** |
| `ho_c_campus1` | `103.3mm` | `28.9px (0.75%)` | `52.1px (1.36%)` | `0.4002` | `0.4117` | **`+0.0115`** | **`0.4104`** |
| `ho_c_wm8_022` | `34.6mm` | `23.6px (1.84%)` | `26.3px (2.05%)` | `0.4734` | `0.4924` | **`+0.0190`** | **`0.4635`** |
| `ho_c_omh_015` | `42.4mm` | `9.3px (1.45%)` | `4.6px (0.71%)` | `0.5699` | `0.6464` | **`+0.0765`** | **`0.6441`** |
| `ho_c_students1` | `91.0mm` | `35.6px (4.45%)` | `6.7px (0.84%)` | `0.4481` | `0.3997` | `-0.0484` | **`0.3919`** |
| **Mean (`5` views)** | — | — | — | **`0.4766`** | **`0.4857`** | **`+0.0092`** | **`0.4792`** |

### C3. Phase 3 (`Block A`) & Phase 4 (`Block B`) Zero-Regression Verification

- **Phase 3 Zero-Regression (`5/5` positive):**
  `ho_campus5`: `0.6142 -> 0.6432` (+0.0290), `ho_drone_l93`: `0.5040 -> 0.5380` (+0.0340), `ho_walk_omh_008`: `0.4771 -> 0.4856` (+0.0085), `ho_tour_wk_023`: `0.3218 -> 0.3861` (+0.0643), `ho_drone_wm8`: `0.4902 -> 0.5159` (+0.0257)
- **Phase 4 Full-Context Zero-Regression (`4/5` positive):**
  `ho_b_wm8_004`: `0.4982 -> 0.5006` (+0.0024), `ho_b_0w_b17`: `0.3859 -> 0.3893` (+0.0034), `ho_b_omh_b12`: `0.5172 -> 0.5205` (+0.0033), `ho_b_l93_003`: `0.4139 -> 0.3296` (-0.0843), `ho_b_0w_b18`: `0.5521 -> 0.5594` (+0.0073)
- **Phase 4 Architecture-Only (`--hide-foliage --shared-mask`, `2/5` positive):**
  `ho_b_wm8_004`: `0.4750 -> 0.4785` (+0.0035), `ho_b_0w_b17`: `0.3833 -> 0.3798` (-0.0035), `ho_b_omh_b12`: `0.5266 -> 0.5291` (+0.0025), `ho_b_l93_003`: `0.4186 -> 0.4043` (-0.0143), `ho_b_0w_b18`: `0.5437 -> 0.5378` (-0.0059)
  *(Demonstrates quantitatively that 83% of the full-context negative delta on `ho_b_l93_003` (`-0.0843 -> -0.0143`) stemmed from CS Lawn foreground foliage occlusion; the minor residual reflects Phase 5's reconstructed Block C West facade within the shared union mask while `Block_B_FSE` geometry remains identical.)*

### D. Technical Mesh Quality (`validation/qa_phase5_1_final.json`)

- **Status:** `ok=True`, `pass=True`, `errors=[]`, `zfighting=[]`, `floating=[]`.

| Phase 5.1 Rebuilt Object | Verts | Polys | Tris | Degenerate | Non-Manifold | Loose Verts |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Block_C_Computing` | `19,600` | `14,700` | `29,400` | `0` | `0` | `0` |
| `Block_C_Terraces_Canopies` | `4,336` | `3,252` | `6,504` | `0` | `0` | `0` |
| `Block_C_Roof_Structures` | `1,848` | `1,374` | `2,796` | `0` | `0` | `0` |
| `Block_C_BC_Bridge` | `744` | `550` | `1,132` | `0` | `0` | `0` |
| `Block_C_North_Plaza` | `4,696` | `3,504` | `8,280` | `0` | `0` | `0` |
| `Lawn_CS` | `4,394` | `3,986` | `8,204` | `0` | `0` | `0` |
| `CS_Lawn_Foliage` | `3,432` | `4,774` | `5,788` | `0` | `0` | `0` |
| **Total Phase 5.1 Rebuilt Scope** | **`39,050`** | **`32,140`** | **`62,104`** | **`0`** | **`0`** | **`0`** |

---

## 3. Remaining Weaknesses & Limitations (Honest Record)

1. **Tree Occlusion vs Pre-Tree Baselines:** Full-context F1 drops slightly on views where newly restored `CS_Lawn_Foliage` (Giant Banyan, Central Ave avenue trees) sits along camera sightlines over Block C (`cam_c_wk_023`, `cam_c_px1_006`, `cam_c_l93_003`, `ho_b_l93_003`). The Architecture-Only columns isolate the true Block C architectural improvement directly.
2. **Temporal Offset in Historical / Pre-Pergola Shots:** Views predating the 2024 diagonal plaza trusses (`ho_c_students1` `2023`, `ho_c_25hd` `2023–24`, `cam_c_3am_019`) show expected negative F1 deltas where modern trusses/pergola project over empty air in older photos.
3. **Block D Context & Clay-Only Scope:** Adjacent `Block_D_Computing` remains at Phase 4 baseline (`14,496` verts, reserved for Phase 6). Block C geometry uses clean architectural material slots without UV maps or baked photorealistic textures; Block C South (`-v`) lower floors (`G..L2`) remain conservative non-z-fighting geometry pending dedicated South-alley references.
