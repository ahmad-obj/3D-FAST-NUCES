"""FSM (Block A) Terraced Courtyard architectural & spatial reconstruction.

Built strictly from calibrated Phase 3 metrology (`campus_parameters.json: site.fsm_courtyard`):
  - Terraced ground (`z = 2.13 m`), +0.45..0.90 m above Central Ave with retaining edge
    and 5-step red-brick-cheeked entrance stair at `(-84.3, 18.08)`.
  - Axial N-S (`u = -109.75`) and E-W (`v = 18.08`) walkways dividing 4 lawn quadrants
    with trimmed boxwood hedges and flanking rosebeds east of Block A Landing.
  - Notched-corner Fountain Plaza at `(-97.8, 18.08)` with `4.8 m` outer rim & 3-tier fountain.
  - NE circular stepped brick planter & conifer (`-96.5, 39.2`), SE circular stepped
    amphitheater (`-97.5, -3.5`), 3 Flagpoles (`-101.5, 7.5`), EE Lawn conifer (`-96.0, -32.0`),
    and Block A North teardrop driveway island (`-125.0, 66.5`).

Separates architectural masonry/hardscape (`FSM_Courtyard`) from stylized organic
hedges/conifers (`FSM_Courtyard_Foliage`) for clean architecture-only validation.
"""
import math
import bmesh
from core.gis_loader import terrain_z, uv_to_xy
from core.arch_primitives import add_uv_box, add_cylinder_uv, add_prism_uv, finalize_bmesh_object


def _courtyard_z(u, z_west=2.13, z_east=1.68, u_west=-115.6, u_east=-85.5):
    """Smoothly grade courtyard elevation (~1.5% drainage slope) from 2.13 m at Block A landing to 1.68 m at Central Ave curb."""
    if u <= u_west:
        return z_west
    if u >= u_east:
        return z_east
    t = (u - u_west) / (u_east - u_west)
    return z_west * (1.0 - t) + z_east * t


def _add_sloped_uv_quad(bm, u0, u1, v0, v1, z_fn, dz_bot, dz_top, mat_idx=0):
    """Build sloped prism across [u0, u1] x [v0, v1] following courtyard_z(u) for top/bottom faces."""
    z0_b = z_fn(u0) + dz_bot
    z1_b = z_fn(u1) + dz_bot
    z0_t = z_fn(u0) + dz_top
    z1_t = z_fn(u1) + dz_top
    from core.arch_primitives import uv_point_3d
    vb = [
        bm.verts.new(uv_point_3d(u0, v0, z0_b)),
        bm.verts.new(uv_point_3d(u1, v0, z1_b)),
        bm.verts.new(uv_point_3d(u1, v1, z1_b)),
        bm.verts.new(uv_point_3d(u0, v1, z0_b)),
    ]
    vt = [
        bm.verts.new(uv_point_3d(u0, v0, z0_t)),
        bm.verts.new(uv_point_3d(u1, v0, z1_t)),
        bm.verts.new(uv_point_3d(u1, v1, z1_t)),
        bm.verts.new(uv_point_3d(u0, v1, z0_t)),
    ]
    f_b = bm.faces.new(list(reversed(vb)))
    f_b.material_index = mat_idx
    f_t = bm.faces.new(vt)
    f_t.material_index = mat_idx
    for i in range(4):
        j = (i + 1) % 4
        fs = bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
        fs.material_index = mat_idx


def _add_ring_step(bm, cu, cv, r_outer, r_inner, z0, z1, segs=24, mat_idx=0):
    """Build a hollow circular stepped ring prism via segs quad sectors."""
    for i in range(segs):
        a0 = (i / float(segs)) * 2.0 * math.pi
        a1 = ((i + 1) / float(segs)) * 2.0 * math.pi
        pts = [
            (cu + r_outer * math.cos(a0), cv + r_outer * math.sin(a0)),
            (cu + r_outer * math.cos(a1), cv + r_outer * math.sin(a1)),
            (cu + r_inner * math.cos(a1), cv + r_inner * math.sin(a1)),
            (cu + r_inner * math.cos(a0), cv + r_inner * math.sin(a0)),
        ]
        add_prism_uv(bm, pts, z0, z1, mat_idx=mat_idx)


def _add_conifer(bm, cu, cv, z_base, max_r, height, mat_trunk, mat_leaf):
    """Add simplified tiered Araucaria/conifer silhouette (minimal clean geometry)."""
    add_cylinder_uv(bm, cu, cv, max(0.14, max_r * 0.10), z_base, z_base + height * 0.85, segs=8, mat_idx=mat_trunk)
    tiers = 5
    for k in range(tiers):
        frac = k / float(tiers)
        tz0 = z_base + height * (0.20 + 0.145 * k)
        tz1 = tz0 + height * 0.18
        r_bot = max_r * (1.0 - 0.72 * frac)
        add_cylinder_uv(bm, cu, cv, r_bot, tz0, tz0 + (tz1 - tz0) * 0.55, segs=12, mat_idx=mat_leaf)
        add_cylinder_uv(bm, cu, cv, r_bot * 0.58, tz0 + (tz1 - tz0) * 0.55, tz1, segs=12, mat_idx=mat_leaf)


def build_fsm_courtyard(col_arch, col_land, mats, terrain_plane, site_params, block_a_params):
    """Build FSM Courtyard masonry/hardscape and separate foliage massing."""
    fc_cfg = site_params["fsm_courtyard"]
    b_fp = block_a_params["footprint_uv"]
    b_h = block_a_params["heights_above_plinth_m"]
    z_g0 = terrain_z(*uv_to_xy(b_fp["uc"], b_fp["vc"]), terrain_plane) + block_a_params["plinth_step_h_m"]
    z_west = z_g0 - 0.60  # Terrace datum ~2.13 m flush below Block A East landing
    ew_v = fc_cfg["ew_walkway_v"]
    ns_u = fc_cfg["ns_walkway_u"]
    z_ave = terrain_z(*uv_to_xy(-83.1, ew_v), terrain_plane) + 0.12
    z_east = z_ave + fc_cfg.get("central_ave_step_z_m", 0.45)  # ~1.67 m (0.45 m 2-step rise above Central Ave)
    cz = lambda u: _courtyard_z(u, z_west=z_west, z_east=z_east, u_west=-115.6, u_east=-85.5)

    bm = bmesh.new()
    mat_list = [
        mats["paver_grey"],     # 0 walkways & plazas
        mats["grass"],          # 1 lawn turf
        mats["red_brick"],      # 2 curbs, cheek walls, pool outer rim, planters
        mats["turquoise_tile"], # 3 fountain inner basin
        mats["water_fountain"], # 4 fountain water
        mats["sandstone"],      # 5 steps, fountain bowls, retaining stone
        mats["steel"],          # 6 flagpoles
        mats["plaque_white"],   # 7 white trim / amphitheater cap
    ]

    u_west = -120.75
    u_east = -85.50
    v_south = -21.20
    v_north = 55.60

    # 1. Retained Structural Terrace Base (sloped top following cz(u)) & Perimeter Brick Retaining Curb
    _add_sloped_uv_quad(bm, u_west, u_east, v_south, v_north, cz, -0.85, -0.08, mat_idx=5)
    add_uv_box(bm, u_east + 0.15, 0.5 * (v_south + v_north), 0.35, v_north - v_south,
               z_ave - 0.35, z_east + 0.08, mat_idx=2)

    # 2. Central Ave Axial Entrance 2-Step Brick-Cheeked Stair (`u = -85.5 .. -83.1`, `v = 18.08 ± 2.25`, +0.45m rise)
    stair_u0, stair_u1 = u_east, -83.1
    step_h = (z_east - z_ave) / 2.0
    add_uv_box(bm, stair_u0 + 0.65, ew_v, 1.32, 4.40, z_ave - 0.20, z_east - 0.5 * step_h, mat_idx=2)
    add_uv_box(bm, stair_u0 + 1.85, ew_v, 1.15, 4.40, z_ave - 0.20, z_ave + 0.35 * step_h, mat_idx=2)
    add_uv_box(bm, stair_u0 + 0.65, ew_v, 1.24, 4.24, z_east - 0.5 * step_h - 0.02, z_east - 0.5 * step_h + 0.02, mat_idx=0)
    add_uv_box(bm, stair_u0 + 1.85, ew_v, 1.08, 4.24, z_ave + 0.35 * step_h - 0.02, z_ave + 0.35 * step_h + 0.02, mat_idx=0)
    for sgn in (-1.0, 1.0):
        add_uv_box(bm, 0.5 * (stair_u0 + stair_u1), ew_v + sgn * 2.40,
                   stair_u1 - stair_u0 + 0.3, 0.42, z_ave - 0.20, z_east + 0.20, mat_idx=2)

    # 3. 4 Quadrant Grass Lawns (`cz(u)`) + Brick Borders + Flanking Rosebeds
    ns_hw = 0.5 * fc_cfg["ns_walkway_w"]
    ew_hw = 0.5 * fc_cfg["ew_walkway_w"]
    u_wing_apron = -118.40
    u_east_curb = -87.00
    quads = [
        (u_wing_apron + 0.15, ns_u - ns_hw - 0.15, ew_v + ew_hw + 0.15, v_north - 1.2),  # NW
        (u_wing_apron + 0.15, ns_u - ns_hw - 0.15, v_south + 1.2, ew_v - ew_hw - 0.15),  # SW
        (ns_u + ns_hw + 0.15, u_east_curb - 0.15, ew_v + ew_hw + 0.15, v_north - 1.2),   # NE
        (ns_u + ns_hw + 0.15, u_east_curb - 0.15, v_south + 1.2, ew_v - ew_hw - 0.15),   # SE
    ]
    for q_u0, q_u1, q_v0, q_v1 in quads:
        _add_sloped_uv_quad(bm, q_u0, q_u1, q_v0, q_v1, cz, -0.08, 0.01, mat_idx=1)

    z_rose = cz(-113.0)
    for rv0, rv1 in ((9.40, ew_v - ew_hw - 0.25), (ew_v + ew_hw + 0.25, 26.80)):
        add_uv_box(bm, -113.0, 0.5 * (rv0 + rv1), 3.40, rv1 - rv0, z_rose - 0.05, z_rose + 0.14, mat_idx=2)
        add_uv_box(bm, -113.0, 0.5 * (rv0 + rv1), 2.95, rv1 - rv0 - 0.45, z_rose + 0.05, z_rose + 0.16, mat_idx=1)

    # 4. Crisp Grey Paved Walkways following courtyard slope
    _add_sloped_uv_quad(bm, u_west, u_wing_apron, v_south, v_north, cz, -0.08, 0.035, mat_idx=0)
    _add_sloped_uv_quad(bm, u_east_curb, u_east, v_south, v_north, cz, -0.08, 0.035, mat_idx=0)
    _add_sloped_uv_quad(bm, u_west, u_east, v_south, v_south + 1.22, cz, -0.08, 0.035, mat_idx=0)
    _add_sloped_uv_quad(bm, u_west, u_east, v_north - 1.22, v_north, cz, -0.08, 0.035, mat_idx=0)
    _add_sloped_uv_quad(bm, ns_u - ns_hw, ns_u + ns_hw, v_south - 0.8, v_north + 0.8, cz, -0.08, 0.045, mat_idx=0)
    _add_sloped_uv_quad(bm, -115.6, u_east, ew_v - ew_hw, ew_v + ew_hw, cz, -0.08, 0.045, mat_idx=0)

    # 5. Stepped Notched-Corner Fountain Plaza (`-97.8, 18.08`, local z_t = cz(f_u))
    f_u, f_v = fc_cfg["fountain_center_uv"]
    z_t = cz(f_u)
    pw = fc_cfg["fountain_plaza_w"]
    add_uv_box(bm, f_u, f_v, pw + 0.80, pw + 0.80, z_t - 0.05, z_t + 0.055, mat_idx=2)
    add_uv_box(bm, f_u, f_v, pw, pw, z_t + 0.04, z_t + 0.09, mat_idx=0)
    # Build notched-corner square basin polygon (outer 4.8 m, inner 4.2 m, notch 0.6 m)
    ho = 0.5 * fc_cfg["fountain_pool_outer_w"]
    hi = 0.5 * fc_cfg["fountain_pool_inner_w"]
    nw = fc_cfg["fountain_notch_w"]
    outer_notch_pts = [
        (f_u - ho + nw, f_v - ho), (f_u + ho - nw, f_v - ho),
        (f_u + ho - nw, f_v - ho + nw), (f_u + ho, f_v - ho + nw),
        (f_u + ho, f_v + ho - nw), (f_u + ho - nw, f_v + ho - nw),
        (f_u + ho - nw, f_v + ho), (f_u - ho + nw, f_v + ho),
        (f_u - ho + nw, f_v + ho - nw), (f_u - ho, f_v + ho - nw),
        (f_u - ho, f_v - ho + nw), (f_u - ho + nw, f_v - ho + nw),
    ]
    inner_notch_pts = [
        (f_u - hi + nw, f_v - hi), (f_u + hi - nw, f_v - hi),
        (f_u + hi - nw, f_v - hi + nw), (f_u + hi, f_v - hi + nw),
        (f_u + hi, f_v + hi - nw), (f_u + hi - nw, f_v + hi - nw),
        (f_u + hi - nw, f_v + hi), (f_u - hi + nw, f_v + hi),
        (f_u - hi + nw, f_v + hi - nw), (f_u - hi, f_v + hi - nw),
        (f_u - hi, f_v - hi + nw), (f_u - hi + nw, f_v - hi + nw),
    ]
    add_prism_uv(bm, outer_notch_pts, z_t + 0.08, z_t + 0.52, mat_idx=2)
    add_prism_uv(bm, inner_notch_pts, z_t + 0.12, z_t + 0.54, mat_idx=3)
    water_pts = [(u * 0.96 + f_u * 0.04, v * 0.96 + f_v * 0.04) for u, v in inner_notch_pts]
    add_prism_uv(bm, water_pts, z_t + 0.14, z_t + 0.44, mat_idx=4)
    # 3-Tier Fountain Pedestal & Bowls
    add_cylinder_uv(bm, f_u, f_v, 0.34, z_t + 0.14, z_t + 2.38, segs=14, mat_idx=5)
    add_cylinder_uv(bm, f_u, f_v, 1.32, z_t + 1.02, z_t + 1.22, segs=18, mat_idx=5)
    add_cylinder_uv(bm, f_u, f_v, 0.92, z_t + 1.62, z_t + 1.78, segs=18, mat_idx=5)
    add_cylinder_uv(bm, f_u, f_v, 0.52, z_t + 2.15, z_t + 2.28, segs=16, mat_idx=5)

    # 6. NE Circular Stepped Brick Planter (`-96.5, 39.2`) & SE Circular Amphitheater (`-97.5, -3.5`)
    ne_c = fc_cfg["ne_pine_circle"]
    z_ne = cz(ne_c["cu"])
    _add_ring_step(bm, ne_c["cu"], ne_c["cv"], ne_c["r_outer"], ne_c["r_inner"], z_ne, z_ne + 0.22, segs=24, mat_idx=5)
    _add_ring_step(bm, ne_c["cu"], ne_c["cv"], ne_c["r_inner"], ne_c["r_inner"] - 0.55, z_ne + 0.20, z_ne + 0.48, segs=24, mat_idx=2)
    add_cylinder_uv(bm, ne_c["cu"], ne_c["cv"], ne_c["r_inner"] - 0.52, z_ne, z_ne + 0.36, segs=20, mat_idx=1)

    se_c = fc_cfg["se_amphitheater_circle"]
    z_se = cz(se_c["cu"])
    _add_ring_step(bm, se_c["cu"], se_c["cv"], se_c["r_outer"], se_c["r_outer"] - 0.55, z_se, z_se + 0.44, segs=24, mat_idx=2)
    _add_ring_step(bm, se_c["cu"], se_c["cv"], se_c["r_outer"] - 0.55, se_c["r_inner"], z_se, z_se + 0.24, segs=24, mat_idx=5)
    add_cylinder_uv(bm, se_c["cu"], se_c["cv"], se_c["r_inner"], z_se - 0.02, z_se + 0.06, segs=24, mat_idx=0)

    # 7. 3 Flagpoles Plinth & Poles (`-101.5, -19.2`, aligned with campus-100, f_013, px1) + Block A-to-B Canopy
    fp_u, fp_v = fc_cfg["flagpoles_uv"]
    z_fp = cz(fp_u)
    add_uv_box(bm, fp_u, fp_v, 3.80, 1.35, z_fp - 0.02, z_fp + 0.36, mat_idx=2)
    add_uv_box(bm, fp_u, fp_v, 3.88, 1.42, z_fp + 0.34, z_fp + 0.42, mat_idx=7)
    for du_f in (-1.15, 0.0, 1.15):
        add_cylinder_uv(bm, fp_u + du_f, fp_v, 0.055, z_fp + 0.40, z_fp + 8.60, segs=8, mat_idx=6)

    # Teal barrel-vault / pitched walkway canopy linking Block A SE open colonnade to Block B North Stair (`campus-100`, `f_013`)
    z_can_bot = terrain_z(*uv_to_xy(-122.0, -21.0), terrain_plane) + 0.12
    add_uv_box(bm, -122.2, -21.2, 4.20, 4.40, z_can_bot + 3.05, z_can_bot + 3.30, mat_idx=3)
    for cu_c in (-123.9, -120.5):
        for cv_c in (-22.8, -19.8):
            add_cylinder_uv(bm, cu_c, cv_c, 0.075, z_can_bot - 0.15, z_can_bot + 3.08, segs=8, mat_idx=6)

    # 8. EE Lawn Circular Planter Ring (`-96.0, -32.0`) & Block A North Teardrop Turning Island (`-125.0, 66.5`)
    ee_c = fc_cfg["ee_pine_circle"]
    z_ee = terrain_z(*uv_to_xy(ee_c["cu"], ee_c["cv"]), terrain_plane) + 0.25
    _add_ring_step(bm, ee_c["cu"], ee_c["cv"], ee_c["r_outer"], ee_c["r_outer"] - 0.42, z_ee - 0.25, z_ee + 0.32, segs=18, mat_idx=2)
    add_cylinder_uv(bm, ee_c["cu"], ee_c["cv"], ee_c["r_outer"] - 0.40, z_ee - 0.20, z_ee + 0.22, segs=16, mat_idx=1)

    isl = fc_cfg["north_turning_island"]
    z_isl = terrain_z(*uv_to_xy(isl["cu"], isl["cv"]), terrain_plane) + 0.10
    isl_pts = [
        (isl["cu"] + isl["r_u"] * math.cos(i * 2.0 * math.pi / 20.0),
         isl["cv"] + isl["r_v"] * math.sin(i * 2.0 * math.pi / 20.0))
        for i in range(20)
    ]
    add_prism_uv(bm, isl_pts, z_isl - 0.15, z_isl + 0.22, mat_idx=0)
    isl_inner = [(isl["cu"] + (u - isl["cu"]) * 0.85, isl["cv"] + (v - isl["cv"]) * 0.85) for u, v in isl_pts]
    add_prism_uv(bm, isl_inner, z_isl + 0.10, z_isl + 0.26, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_court = finalize_bmesh_object(
        bm, "FSM_Courtyard", col_arch, mat_list,
        confidence="Measured",
        sources=["VID-06 (tour_0w/f_022)", "VID-02 (drone_l93)", "IMG-OFF-03", "IMG-OFF-04"],
        notes="Phase 3.4 terraced FSM courtyard: Central Ave stairs, 4 lawn quadrants, rosebeds, notched fountain plaza, NE/SE planters, flagpoles & N driveway island.",
    )

    # 9. Separate Vegetation Layer (`FSM_Courtyard_Foliage`) for boxwood hedges & signature conifers
    bm_fol = bmesh.new()
    fol_mats = [mats["bark_brown"], mats["foliage_green"], mats["chair_red"]]
    # Boxwood hedges trimming inner edges of the 4 lawn quadrants along axial walkways
    for q_u0, q_u1, q_v0, q_v1 in quads:
        u_near_ns = q_u1 - 0.28 if q_u1 < ns_u else q_u0 + 0.28
        _add_sloped_uv_quad(bm_fol, u_near_ns - 0.22, u_near_ns + 0.22, q_v0 + 0.3, q_v1 - 0.3, cz, 0.0, 0.42, mat_idx=1)
        v_near_ew = q_v0 + 0.28 if q_v0 > ew_v else q_v1 - 0.28
        _add_sloped_uv_quad(bm_fol, q_u0 + 0.3, q_u1 - 0.3, v_near_ew - 0.22, v_near_ew + 0.22, cz, 0.0, 0.42, mat_idx=1)
    for rv0, rv1 in ((9.8, 15.8), (20.4, 26.4)):
        add_uv_box(bm_fol, -113.0, 0.5 * (rv0 + rv1), 2.5, rv1 - rv0 - 0.6, z_rose + 0.14, z_rose + 0.52, mat_idx=1)
        add_uv_box(bm_fol, -113.0, 0.5 * (rv0 + rv1), 1.6, rv1 - rv0 - 1.2, z_rose + 0.48, z_rose + 0.58, mat_idx=2)

    _add_conifer(bm_fol, ne_c["cu"], ne_c["cv"], z_ne + 0.34, 2.65, 9.2, 0, 1)
    _add_conifer(bm_fol, ee_c["cu"], ee_c["cv"], z_ee + 0.18, 2.25, 8.6, 0, 1)
    _add_conifer(bm_fol, -114.5, 42.0, cz(-114.5), 1.65, 5.8, 0, 1)

    bmesh.ops.recalc_face_normals(bm_fol, faces=bm_fol.faces)
    finalize_bmesh_object(
        bm_fol, "FSM_Courtyard_Foliage", col_land, fol_mats,
        confidence="Estimated",
        sources=["VID-06 (tour_0w/f_022)", "IMG-OFF-03", "IMG-OFF-04"],
        notes="Low trimmed quadrant boxwood hedges, rosebeds, and signature NE/EE courtyard conifers.",
    )
    return obj_court
