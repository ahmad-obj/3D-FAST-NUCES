# Phase 4 — Block B & Front Garden Issue Register (Audit -> Pass 1 -> Pass 2 Final)

**Baseline Audited:** `phase3-architectural-fidelity` (`11859e6`), `blend/FAST_Islamabad_Phase3_Architectural_Fidelity.blend`  
**Development Branch:** `phase4-block-b-fidelity`  
**Methodology:** Direct visual inspection of Phase 3 mesh geometry (`renders/phase4/audit_p3/*.png`), `qa_check.py --profile render --eps 0.005` mesh audit (`1,049` coplanar z-fighting pairs, ~80 floating stair islands in Phase 3), 4K reference (`fse-photo-2.webp`), 12 calibrated dev views + 5 strictly held-out evaluation views, GIS (`OSM 979951496`, `1213959863`), and multi-view bundle adjustment (`scripts/metrology/solve_block_b_bundle.py`).

---

## 1. Spatial Placement & Massing Errors

| ID | Priority | Element | Phase 3 State (`Block_B_FSE`) | Observed Reality & Multi-View Evidence | Pass 1 & Pass 2 Resolution Status |
|---|---|---|---|---|---|
| **B-S01** | **P0** | **Outer Facade Windows Buried Inside Core (`-u`, `-v`, `+u`) & Z-Fighting** | `block_b_fse.py` placed `add_recessed_window_wall` inside solid structural core boxes -> blank outer walls & `1,049` coplanar z-fighting pairs. | Outer `-u`, `-v`, `+u`, `+v` facades have recessed G/L1 windows with arched/molded stone headers, horizontal teal bands, projecting L2 box windows, and `L1+L2` dark-glass corner wraps (`solar_bq/f_008`, `6p8_west_04`, `0w_b_15`). | **FIXED (Pass 1 + Pass 2):** Structural core inset `0.65 m` behind outer facades (`max_edge_deviation_m = 0.807 m` vs OSM `979951496`); full recessed outer bays built; Pass 2 added corbel alignment fix eliminating `368` tangent-flipped outlier verts (`-u`, `+v`). `qa_check.py`: **0 z-fighting**. |
| **B-S02** | **P0** | **Blank End Walls Past North & East Stair Porticos** | Large blank featureless wall slabs east of East stair (`u=-89..-79`) and north of North stair (`v=-30..-22`). | North wing continues past North stair (`1` enclosed window bay + tall column + `L1+L2` dark-glass `NE_NORTH` wrap + turquoise domelet); East wing continues past East stair (`2` enclosed bays + `NE_EAST` wrap + domelet). | **FIXED (Pass 1 + Pass 2):** Authentic enclosed end bays, fluted transition columns, `L1+L2` dark-glass wraps, and roof domelets added; Pass 2 shifted `NE_NORTH` end wall span clear of `NE_NORTH` glass wrap (`u ∈ [-146.3, -131.1]`). |
| **B-S03** | **P1** | **Erroneous West `-u` Carport Canopy** | Attached a `5.4 × 24 m` grey carport canopy onto Block B's West `-u` facade (`u=-152.2`). | `solar_bq/f_008`, `f_009`, and `p2_solar_007` prove Block B's West `-u` facade meets the West service lane cleanly with **no attached carport**. | **FIXED (Pass 1):** Erroneous West carport removed (`u >= -149.86`); verified in `p4_final_cam_b_p2_solar_007.png` (`ArchF1: 0.434 -> 0.474`). |
| **B-S04** | **P1** | **Block B–C Connector Bridge & Block A–B Teal Canopy Alignment** | Block B–C bridge sat at Block C's higher slabs; Block A–B canopy was a flat green rectangle. | `drone_l93/frame_003`, `tour_wk/f_022`, `p2_0w_011`: 2-level covered concrete bridge between Block B SE wing (`L1/L2`) and Block C; curved barrel-vaulted teal canopy spanning Block A SE -> Block B North end (`v=-23.5..-19.7`). | **FIXED (Pass 1 + Pass 2):** Curved barrel-vaulted teal A–B canopy built; 2-level covered B–C skybridge refined (`Block_C_Computing` B–C alley clear of tables). |

---

## 2. Building Proportion & Silhouette Issues

| ID | Priority | Component | Phase 3 State | Observed Reality & Evidence | Pass 1 & Pass 2 Resolution Status |
|---|---|---|---|---|---|
| **B-P01** | **P0** | **Floor-by-Floor Heights & Overhanging L2 Cornice** | `h_g=3.80, h_l1=3.70, h_l2=3.80, cornice=0.65` (`12.55 m`), thin fascia, no soffit corbels. | `tour_px1/f_005` & `fse-photo-2.webp`: `g_h=3.95, l1_h=3.80, l2_h=3.70, cornice_h=1.15` (`12.60 m` wing eave above `z_g0 = 2.751 m`), deep overhang with stepped stone corbel brackets and turquoise upper frieze. | **FIXED (Pass 1 + Post-Pass 2 Validation Fix):** Calibrated floor heights (`measured wing_cornice_top = 12.66 m` incl. `6 cm` cap), projecting cornice, turquoise frieze, and corbels; tangent signs on `-u`/`+v` corbel brackets corrected after `validate_scene.py` check. |
| **B-P02** | **P1** | **Wing Bay Rhythm & Asymmetric Wide Center Bay** | Equal `4`-bay spacing (`4 × 4.9 m`). | `[3.95, 5.40, 3.95] | col | [4.30]` split (`total = 17.6 m`), wide central Bay 2 double classroom openings and 3-part L2 lattice bay. | **FIXED (Pass 1 + Pass 2):** Exact `[3.95, 5.40, 3.95] + [4.30]` rhythm built; Pass 2 added bronze central vertical mullions on Bay 2 G & L1 glazed classroom openings. |

---

## 3. Curved / Spiral Stair / Dome / Roof Geometry Issues

| ID | Priority | Component | Phase 3 State | Observed Reality & Evidence | Pass 1 & Pass 2 Resolution Status |
|---|---|---|---|---|---|
| **B-G01** | **P0** | **Dual Open Helical Spiral Staircases & Porticos** | Floating rectangular tread boxes (~80 islands), solid center pole, **3 nonexistent portico roof domelets**, no L1/L2 landings. | Monumental open 3-story portico frame (`7.6 m × 3.6 m`), **NO portico domelets**, taller crown parapet with turquoise pier bands + dentils, sweeping smooth-soffit cantilevered helical stair with open central void and G/L1/L2 corridor landings. | **FIXED (Pass 1 + Pass 2):** Smooth manifold `add_helical_stair_ribbon`; Pass 2 removed stray portico side-nibs for full open passage, raised crown parapet `+0.42 m`, increased flights to `30` steps, and seated `0.042 m` balusters `6 cm` inside slab rim (**0 floating islands**). |
| **B-G02** | **P0** | **45° Chamfered Center Portal & L2 Clerestory** | Flat dark slab, zero recess, no jali, wrong tall pointed arch in early Pass 1 attempt. | Wide (`4.05 m`) glazed curtain storefront (`2×4` mullions, double doors, FAST emblem) in turquoise segmental lintel surround, **3 stacked white stone jali panels** in turquoise trim per cheek, **2 turquoise horizontal cheek bands**, `"B"` plaque, 2 engaged domelet columns, 6-bay L2 clerestory + 4-step white marble landing. | **FIXED (Pass 1 + Pass 2):** Pass 2 overhauled `_add_chamfer_portal` to `4.05 m` curtain storefront, added 3-stack jali panels + 2 cheek bands + `"B"` plaque + turquoise-inset square pedestals, eliminating the Pass 1 narrow dark gothic-arch artifact. |
| **B-G03** | **P0** | **Segmental Arch Verandas, L1 Jali Balustrades & L2 Mashrabiya Bays** | Hanging box blocks, flat slabs on L1 rails, flat glass crosses on L2. | Smooth segmental arches with raised archivolts, perforated stone L1 jali balustrades, and deep projecting charcoal L2 mashrabiya lattice window boxes on stone sills. | **FIXED (Pass 1 + Pass 2):** Smooth segmental arch bays & L1 jali rails built; Pass 2 deepened L2 black steel mashrabiya bay boxes (`0.34 m` projection, `4/5` mullion subdivisions) + hood/sill trim. |
| **B-G04** | **P1** | **Block B Dome & Rooftop Structures** | Generic dome, flat hugging solar panels, chunky Pass 1 roof pavilion, missing tanks. | Clerestory podium + 12-sided windowed turquoise drum with stepped white collars + smooth bulbous-ogive cupola with meridian/diamond ribs & lotus finial (`apex = 20.41 m`), `4` corner domelets, elevated solar truss canopies, slender SW open octagonal mushroom gazebo (`r=2.05 m`), `5` blue tanks (`3` SW + `2` North), perimeter AC rows. | **FIXED (Pass 1 + Pass 2):** Modular `Block_B_Dome` + `Block_B_Roof_Structures`; Pass 2 refined dome collars/cupola/lotus finial, replaced chunky SW pavilion with slender open-post gazebo, extended SW solar canopies, and added `3 SW + 2 North` blue water tanks. |

---

## 4. Front Garden & Courtyard Zone Issues (`EE Lawn` & `Block_B_Courtyard`)

| ID | Priority | Element | Phase 3 State | Observed Reality & Evidence | Pass 1 & Pass 2 Resolution Status |
|---|---|---|---|---|---|
| **B-L01** | **P0** | **Courtyard Fountain Plaza, Triangular Beds & Cross-Walkways** | Tiny misplaced box fountain at `(-104.5, -49.5)`; flat void west of `u=-108.29`. | Notched-corner square turquoise fountain (`(-107.2, -49.2)`) with tapered 3-tier carved bowls, stepped paved plaza, boxwood hedges, 2 triangular rosebeds fronting 4-step portal landing, N–S & E–W axial walkways spanning full garden `u ∈ [-124.0, -83.1], v ∈ [-65.2, -22.5]`. | **FIXED (Pass 1 + Pass 2):** Built `scripts/environment/ee_courtyard.py`; Pass 2 rebuilt crisp 4-level marble portal steps + sleek tapered 3-tier fountain bowls (replacing chunky Pass 1 cross) and softly tapered hedges. |
| **B-L02** | **P0** | **Stepped Circular Red-Brick Planter & Araucaria Pine** | Missing in `Lawn_EE` (erroneous small proxy placed in `FSM_Courtyard`). | Prominent 3-ring stepped brick circular planter (`(-94.0, -34.5)`) with perimeter flower pots and 12-tier central Araucaria pine (`walk_6p8/f_009`). | **FIXED (Pass 1 + Pass 2):** Removed erroneous proxy from `FSM_Courtyard`; built authentic 3-ring brick planter + 12-tier Araucaria pine in `Block_B_Courtyard` / `Block_B_Courtyard_Foliage`. |
| **B-L03** | **P2** | **Courtyard Furniture, Lamps, Topiary & Flowerpots** | Zero benches, lamps, or pots in Block B courtyard. | Black park benches, Victorian lanterns, clipped topiary shrubs on corner beds, rose beds, and red terracotta flowerpots flanking portal steps & corner columns. | **FIXED (Pass 1 + Pass 2):** Pass 2 lowered lanterns to `2.25 m` with tapered hex heads, added `4+4` terracotta pot clusters at portal + stair corner pots, added rose clusters, and cleared topiaries out of bench walkways. |

---

## 5. Camera-Match, QA & Validation Issues

| ID | Priority | Issue | Resolution & Final Verified Outcome |
|---|---|---|---|
| **B-C01** | **P0** | **Phase 4 Multi-View Dev + Strictly Held-Out Block B Benchmarks & P3 Regression** | **RESOLVED:** Calibrated **12 Block B dev cameras** (`measurements/calibrated_cameras_phase4.json`) and **5 locked held-out cameras** (`measurements/heldout_cameras_phase4.json`) against actual mesh landmarks (`validation/mesh_landmarks_phase4.json`); verified **Phase 3 vs Phase 4 Block B gains (`+0.028` to `+0.122` ArchF1)** and **zero regression** across all 5 Phase 3 held-out views (`Δ ArchF1 ∈ [-0.0008, +0.0159]`). |
| **B-C02** | **P1** | **`qa_check.py` + `validate_scene.py` Clean Gate** | **RESOLVED:** `qa_check.py --profile render --eps 0.005` **PASS** (`0` errors, `0` z-fighting, `0` floating islands across all 8 `Block_B_*` / `Lawn_EE` objects); `validate_scene.py --phase 4` **PASS** (`0` failures, `0` warnings). |

---

## 6. Uncertain Features & Honest Remaining Limitations

1. **Upstream Phase 2/3 `Block_C_Computing` Silhouette in Oblique West/Skybridge Views (`cam_b_west_04`, `ho_b_l93_003`):** Foreground or adjacent views including `Block_C_Computing` (e.g., `ho_b_l93_003` wide `12.7 mm` courtyard shot: `UnseenRMS = 103.86 px`) still reflect Phase 2's simplified `Block_C` massing & penthouse, plus foreground tree occlusion and uncalibrated ultra-wide radial distortion. Preserved untouched to isolate Phase 4 strictly to Block B & its front garden.
2. **Lower Outer West (`-u`) & South (`-v`) Service-Side Details (`Estimated`):** Ground-floor edge transitions behind perimeter trees in `solar_bq/f_008` and `6p8_west_04` follow verified bay spacing rather than close-up elevation photos (roof/L2/corner wraps/frieze bands are directly observed).
3. **Landscape & Micro-Props Fidelity (`Scoped Proxy`):** Araucaria pine, boxwood hedges, terracotta pots, and solar PV truss bracing use clean low-poly proxy forms suitable for neutral clay architectural verification (`UVs = 0` & unused clay material slots flagged as non-fatal `qa_check.py` warnings).
4. **In-Scope Exclusions:** `06_Interiors`, detailed photorealistic shaders/textures, and full Block C/D reconstruction remain deferred to later phases.

