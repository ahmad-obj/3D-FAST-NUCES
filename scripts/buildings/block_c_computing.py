"""Phase 5 Modular Architectural Builder for Block C (FAST School of Computing).

Reconstructs Block C cleanly as independent, editable modular assemblies:
  1. Block_C_Computing          — Primary structural shell, 17-bay G+L1 colonnade, L2-L4 tiers,
                                  15-module L5-L7 upper span (3+3+3+3+3), open NW/NE portals,
                                  asymmetric West (-u) & East (+u) facades, conservative South (-v).
  2. Block_C_Terraces_Canopies  — 11 open twin-chord Warren diagonal lattice trusses, L2 continuous
                                  sloped awning + posts/railings, L3 NW/NE 2-bay corner awnings,
                                  L4-L7 corner & side balcony railings, L7 curtain sunshades.
  3. Block_C_Roof_Structures    — Open-sided L8 West & East penthouses + canopies + ladders,
                                  2 raised octagonal glazed roof skylights, main & penthouse PV
                                  solar arrays, and L4 + L7 AC condenser rows.
  4. Block_C_BC_Bridge          — B-C lower alley pavement, retaining wall & stainless rail, NW
                                  exterior marble entrance stairs, and 2-level open-sided B-C
                                  covered connector bridge with sloped corrugated canopy roof.

Zero z-fighting, zero floating parts, and strict isolation from Block D (`block_c_d_computing.py`).
"""
import math
import bmesh
from core.gis_loader import load_campus_parameters, terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_cylinder_uv, add_oriented_strut,
    add_solar_array, uv_point_3d, finalize_bmesh_object,
)

# Small offset (m) so adjacent exposed faces never share coplanar planes while overlapping structurally inside
GAP = 0.014


def _compact_finalize(bm, name, col, mat_list, confidence="Measured", sources=None, notes=""):
    """Recalc normals, prune unused material slots cleanly, and finalize object."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    used = sorted({f.material_index for f in bm.faces if 0 <= f.material_index < len(mat_list)})
    if not used:
        used = [0]
    remap = {old_i: new_i for new_i, old_i in enumerate(used)}
    compact_mats = [mat_list[i] for i in used]
    for f in bm.faces:
        f.material_index = remap.get(f.material_index, 0)
    return finalize_bmesh_object(bm, name, col, compact_mats, confidence=confidence, sources=sources, notes=notes)


def _add_sloped_solid_canopy(bm, u0, u1, v_back, v_front, z_back, z_front,
                             thick=0.08, n_bays=4, mat_canopy=3, mat_steel=4,
                             z_post_bot=None, include_front_posts=True,
                             include_rafters=True, post_step=1, open_louvers=0):
    """Build a watertight 3D sloped solid or open-louvered canopy with steel rafters & posts."""
    du = u1 - u0
    bay_u = du / float(max(1, n_bays))
    sgn_fb = 1.0 if v_front >= v_back else -1.0
    if open_louvers > 0:
        # Continuous open-louver slats embedded inside outer rafters (zero end-face z-fighting & zero floating slats!)
        for l_i in range(open_louvers):
            tl = (l_i + 0.5) / float(open_louvers)
            vl = v_back + (v_front - v_back) * tl
            zl = z_back + (z_front - z_back) * tl
            add_uv_box(bm, 0.5 * (u0 + u1), vl, du - 0.24, 0.052, zl - thick - 0.045, zl, mat_idx=mat_canopy)
    else:
        # Continuous sloped canopy plates embedded onto rafters with 1.4cm bay reveal
        for b in range(n_bays):
            bu0 = u0 + b * bay_u + 0.014
            bu1 = u0 + (b + 1) * bay_u - 0.014
            p0 = uv_point_3d(bu0, v_front, z_front)
            p1 = uv_point_3d(bu1, v_front, z_front)
            p2 = uv_point_3d(bu1, v_back, z_back)
            p3 = uv_point_3d(bu0, v_back, z_back)
            vt = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
            vb = [bm.verts.new((p.x, p.y, p.z - thick)) for p in (p0, p1, p2, p3)]
            bm.faces.new(vt).material_index = mat_canopy
            bm.faces.new(list(reversed(vb))).material_index = mat_canopy
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([vb[k], vb[kn], vt[kn], vt[k]]).material_index = mat_canopy

    # Steel rafters & edge beams staggered by 2cm in height and embedded 2cm into canopy underside
    if include_rafters:
        add_uv_box(bm, 0.5 * (u0 + u1), v_front - sgn_fb * 0.06, du - 0.08, 0.09, z_front - thick - 0.09, z_front - thick + 0.02, mat_idx=mat_steel)
        add_uv_box(bm, 0.5 * (u0 + u1), v_back + sgn_fb * 0.06, du - 0.08, 0.09, z_back - thick - 0.09, z_back - thick + 0.02, mat_idx=mat_steel)
        for k in range(n_bays + 1):
            ru = u0 + k * bay_u
            if k == 0:
                ru += 0.12
            elif k == n_bays:
                ru -= 0.12
            add_oriented_strut(
                bm,
                uv_point_3d(ru, v_front - sgn_fb * 0.01, z_front - thick - 0.03),
                uv_point_3d(ru, v_back + sgn_fb * 0.01, z_back - thick - 0.03),
                0.075, 0.095, mat_idx=mat_steel,
            )
    if include_front_posts and z_post_bot is not None:
        step = max(1, int(post_step))
        post_ks = sorted(set(list(range(0, n_bays + 1, step)) + [n_bays]))
        for k in post_ks:
            pu = u0 + k * bay_u
            if k == 0:
                pu += 0.06
            elif k == n_bays:
                pu -= 0.06
            # Posts are 0.115 wide (wider than 0.09 beam) and terminate 2cm inside beam -> zero z-fight
            add_uv_box(bm, pu, v_front - sgn_fb * 0.06, 0.115, 0.115, z_post_bot - 0.04, z_front - thick - 0.04, mat_idx=mat_steel)


def _add_steel_railing_uv(bm, u0, u1, v0, v1, z_bot, height=1.00, n_bars=2, n_posts=4, mat_idx=4):
    """Build a watertight multi-rail stainless steel balustrade with non-coplanar posts & bars."""
    du, dv = u1 - u0, v1 - v0
    length = math.hypot(du, dv)
    if length < 0.2:
        return
    # Posts 0.072m square anchored 4cm below z_bot and capped 2.8cm above top bar
    for k in range(max(2, n_posts)):
        t = k / float(max(1, n_posts - 1))
        pu, pv = u0 + t * du, v0 + t * dv
        add_uv_box(bm, pu, pv, 0.072, 0.072, z_bot - 0.04, z_bot + height + 0.028, mat_idx=mat_idx)
    # Horizontal bars strictly thinner (0.042 / 0.028) & recessed below post cap -> zero coplanar faces
    for r_i in range(n_bars + 1):
        frac = 1.0 if r_i == n_bars else (0.35 + 0.55 * r_i / float(max(1, n_bars)))
        rz = z_bot + frac * height - (0.022 if r_i == n_bars else 0.0)
        thick = 0.042 if r_i == n_bars else 0.028
        add_oriented_strut(
            bm,
            uv_point_3d(u0, v0, rz),
            uv_point_3d(u1, v1, rz),
            thick, thick, mat_idx=mat_idx,
        )


def _add_clean_window_bay(bm, face_dir, u_wall, v_wall, bay_w, wall_t, z0, z1,
                          win_w, win_h, win_sill, mat_wall=0, mat_frame=2, mat_glass=1,
                          n_panes=1, add_sill_trim=True):
    """Build a recessed window bay whose components positively overlap backing piers/spandrels without coplanar faces."""
    wz0 = z0 + win_sill
    wz1 = wz0 + win_h
    recess = 0.20
    pier_w = max(0.14, 0.5 * (bay_w - win_w))
    # Piers step +1.8cm proud at outer plane & span z0..z1, while spandrel/header step back 1.8cm & overlap 2cm behind piers!
    if face_dir in ('+v', '-v'):
        sgn = 1.0 if face_dir == '+v' else -1.0
        vc_pier = v_wall - sgn * 0.5 * wall_t
        vc_panel = vc_pier  # inset equally (-0.018 front & back) -> zero coplanar back face!
        # Spandrel below & header above recessed 1.8cm from front & back, spanning cleanly into left/right piers
        span_hw = min(bay_w - 0.045, win_w + 0.12)
        if win_sill > 0.02:
            add_uv_box(bm, u_wall, vc_panel, span_hw, wall_t - 0.036, z0 + 0.014, wz0 + 0.008, mat_idx=mat_wall)
        if z1 > wz1 + 0.02:
            add_uv_box(bm, u_wall, vc_panel, span_hw, wall_t - 0.036, wz1 - 0.008, z1 - 0.014, mat_idx=mat_wall)
        # Left & right piers: inset 0.014m from bay outer edge so adjacent bays never double-wall; full z0..z1
        for ps in (-1.0, 1.0):
            add_uv_box(bm, u_wall + ps * (0.5 * win_w + 0.5 * (pier_w - 0.016)), vc_pier,
                       pier_w - 0.028, wall_t, z0, z1, mat_idx=mat_wall)
        # Recessed window glass & perimeter frame with >= 1.5cm clearance on ALL planes while overlapping physically
        gv = v_wall - sgn * recess
        add_uv_box(bm, u_wall, gv, win_w + 0.02, 0.026, wz0 + 0.015, wz1 - 0.015, mat_idx=mat_glass)
        fv = v_wall - sgn * (recess - 0.045)
        add_uv_box(bm, u_wall, fv, win_w + 0.09, 0.064, wz0 - 0.01, wz0 + 0.055, mat_idx=mat_frame)
        add_uv_box(bm, u_wall, fv, win_w + 0.09, 0.064, wz1 - 0.055, wz1 + 0.01, mat_idx=mat_frame)
        add_uv_box(bm, u_wall - 0.5 * win_w, fv, 0.06, 0.084, wz0 + 0.025, wz1 - 0.025, mat_idx=mat_frame)
        add_uv_box(bm, u_wall + 0.5 * win_w, fv, 0.06, 0.084, wz0 + 0.025, wz1 - 0.025, mat_idx=mat_frame)
        for p_i in range(1, n_panes):
            mu = u_wall - 0.5 * win_w + win_w * (p_i / float(n_panes))
            add_uv_box(bm, mu, fv, 0.045, 0.056, wz0 + 0.025, wz1 - 0.025, mat_idx=mat_frame)
        if add_sill_trim:
            add_uv_box(bm, u_wall, v_wall + sgn * 0.03, win_w + 0.14, 0.16, wz0 - 0.095, wz0 - 0.015, mat_idx=mat_wall)
    else:
        sgn = 1.0 if face_dir == '+u' else -1.0
        uc_pier = u_wall - sgn * 0.5 * wall_t
        uc_panel = uc_pier  # inset equally (-0.018 front & back) -> zero coplanar back face!
        span_hw = min(bay_w - 0.045, win_w + 0.12)
        if win_sill > 0.02:
            add_uv_box(bm, uc_panel, v_wall, wall_t - 0.036, span_hw, z0 + 0.014, wz0 + 0.008, mat_idx=mat_wall)
        if z1 > wz1 + 0.02:
            add_uv_box(bm, uc_panel, v_wall, wall_t - 0.036, span_hw, wz1 - 0.008, z1 - 0.014, mat_idx=mat_wall)
        for ps in (-1.0, 1.0):
            add_uv_box(bm, uc_pier, v_wall + ps * (0.5 * win_w + 0.5 * (pier_w - 0.016)),
                       wall_t, pier_w - 0.028, z0, z1, mat_idx=mat_wall)
        gu = u_wall - sgn * recess
        add_uv_box(bm, gu, v_wall, 0.026, win_w + 0.02, wz0 + 0.015, wz1 - 0.015, mat_idx=mat_glass)
        fu = u_wall - sgn * (recess - 0.045)
        add_uv_box(bm, fu, v_wall, 0.064, win_w + 0.09, wz0 - 0.01, wz0 + 0.055, mat_idx=mat_frame)
        add_uv_box(bm, fu, v_wall, 0.064, win_w + 0.09, wz1 - 0.055, wz1 + 0.01, mat_idx=mat_frame)
        add_uv_box(bm, fu, v_wall - 0.5 * win_w, 0.084, 0.06, wz0 + 0.025, wz1 - 0.025, mat_idx=mat_frame)
        add_uv_box(bm, fu, v_wall + 0.5 * win_w, 0.084, 0.06, wz0 + 0.025, wz1 - 0.025, mat_idx=mat_frame)
        for p_i in range(1, n_panes):
            mv = v_wall - 0.5 * win_w + win_w * (p_i / float(n_panes))
            add_uv_box(bm, fu, mv, 0.056, 0.045, wz0 + 0.025, wz1 - 0.025, mat_idx=mat_frame)
        if add_sill_trim:
            add_uv_box(bm, u_wall + sgn * 0.03, v_wall, 0.16, win_w + 0.14, wz0 - 0.095, wz0 - 0.015, mat_idx=mat_wall)


def _add_curtain_wall_3x3(bm, u_c, v_front, width, z0, z1, mat_wall=0, mat_frame=2, mat_glass=1, face_dir='+v'):
    """Build a 3-pane x 3-story recessed dark-green reflective curtain wall bay on North (+v) or South (-v)."""
    sgn = 1.0 if face_dir == '+v' else -1.0
    h = z1 - z0
    add_uv_box(bm, u_c, v_front - sgn * 0.14, width + 0.06, 0.14, z0 - 0.02, z1 + 0.02, mat_idx=mat_glass)
    add_uv_box(bm, u_c, v_front - sgn * 0.03, width + 0.04, 0.12, z0 - 0.01, z0 + 0.12, mat_idx=mat_frame)
    add_uv_box(bm, u_c, v_front - sgn * 0.03, width + 0.04, 0.12, z1 - 0.12, z1 + 0.01, mat_idx=mat_frame)
    for k in range(4):
        mu = u_c - width * 0.5 + width * k / 3.0
        add_uv_box(bm, mu, v_front - sgn * 0.02, 0.14, 0.18, z0 + 0.06, z1 - 0.06, mat_idx=mat_frame)
    for k in (1, 2):
        mz = z0 + h * k / 3.0
        add_uv_box(bm, u_c, v_front - sgn * 0.025, width + 0.02, 0.11, mz - 0.06, mz + 0.06, mat_idx=mat_frame)


def build_block_c_modular(col_ext, mats, terrain_plane, params=None):
    """Build Block C across 4 modular editable objects with zero z-fighting & full facade asymmetry."""
    if params is None:
        params = load_campus_parameters()["buildings"]["Block_C_Computing"]

    mat_list = [
        mats["comp_white"],    # 0 ivory/off-white stucco
        mats["glass_green"],   # 1 dark green-teal reflective glazing
        mats["frame_dark"],    # 2 dark charcoal mullions
        mats["canopy_white"],  # 3 white steel/fabric canopies & trusses
        mats["steel"],         # 4 brushed stainless steel railings & ladders
        mats["solar_pv"],      # 5 PV panels
        mats["red_brick"],     # 6 brick accents
        mats["paver_grey"],    # 7 concrete stairs / alley paving
        mats["plaque_white"],  # 8 white marble treads & C plaque
        mats["glass_clear"],   # 9 roof skylights
        mats["roof_grey"],     # 10 corrugated bridge/penthouse metal roof
    ]

    fp = params["footprint_uv"]
    uc, vc, su, sv = fp["uc"], fp["vc"], fp["su"], fp["sv"]
    u_min, u_max = uc - su * 0.5, uc + su * 0.5  # -72.17, -9.47
    v_min, v_max = vc - sv * 0.5, vc + sv * 0.5  # -82.73, -54.96

    z_plaza = params["shared_datum_plaza_z_m"]    # 1.22
    hs = params["heights_above_plaza_m"]
    z_g0 = z_plaza + params["base_z_rel_plaza"]   # 1.62
    z_g2 = z_plaza + hs["g_l1_top"]               # 9.82
    z_l2_top = z_plaza + hs["l2_top"]             # 14.02
    z_l3_top = z_plaza + hs["l3_top"]             # 18.32
    z_l4_top = z_plaza + hs["l4_cornice_top"]     # 23.02
    z_l7_top = z_plaza + hs["l7_roof_top"]        # 35.62
    z_pent_top = z_plaza + hs["penthouse_top"]    # 39.07

    bays = params["bay_layout"]
    tower_w = bays["tower_w_m"]                   # 9.10 m
    portal_w = bays["corner_portal_w_m"]          # 4.20 m
    outer_p = bays["corner_pier_outer_m"]         # 1.00 m
    inner_p = tower_w - outer_p - portal_w        # 3.90 m
    center_span = su - 2.0 * tower_w              # 44.50 m
    u_c0 = u_min + tower_w                        # -63.07
    u_c1 = u_max - tower_w                        # -18.57
    pitch_15 = center_span / 15.0                 # 2.967 m

    l2_rec = bays["l2_recess_m"]                  # 3.60 m
    l34_rec = bays["l34_recess_m"]                # 2.00 m
    l57_rec = bays["l57_recess_m"]                # 2.80 m

    # =========================================================================
    # OBJECT 1: Block_C_Computing (Primary Architectural Shell & All 4 Facades)
    # =========================================================================
    bm = bmesh.new()

    # 0. Hollow Basement Foundation Shell & Plinth (clears B1 Cafeteria interior, embeds below plaza)
    add_uv_box(bm, uc, vc, su - 0.1, sv - 0.1, z_plaza - 4.0, z_plaza - 3.4, mat_idx=0)
    add_uv_box(bm, uc, v_min + 0.5, su, 1.0, z_plaza - 3.4, z_plaza + 0.005, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.5, su, 1.0, z_plaza - 3.4, z_plaza + 0.005, mat_idx=0)
    add_uv_box(bm, u_min + 0.5, vc, 1.0, sv - 2.02, z_plaza - 3.4, z_plaza + 0.005, mat_idx=0)
    add_uv_box(bm, u_max - 0.5, vc, 1.0, sv - 2.02, z_plaza - 3.4, z_plaza + 0.005, mat_idx=0)

    # 1. G + L1 (Double-Height Base: z_plaza -> z_g2 = 9.82m)
    # Main rear core stops at v_max - 4.70 so NW & NE corner portals remain truly OPEN (never plugged!)
    # Central colonnade backing core fills behind central slits only! (z staggered from piers/foundation/dado)
    core_v0 = v_min + 0.48
    core_u_w = su - 0.96
    core_v1_gl1 = v_max - 1.15
    portal_depth = 4.60
    add_uv_box(bm, uc, 0.5 * (core_v0 + (v_max - 4.70)), core_u_w, (v_max - 4.70) - core_v0, z_plaza + 0.06, z_g2 - 0.05, mat_idx=0)
    add_uv_box(bm, uc, 0.5 * ((v_max - 4.72) + core_v1_gl1), center_span + 0.40, core_v1_gl1 - (v_max - 4.72), z_plaza + 0.075, z_g2 - 0.06, mat_idx=0)

    # Corner 2-Story Open Portals (NW & NE) — open front (+v) AND side (-u/+u), depth 4.6m
    for sgn_u in (-1.0, 1.0):
        u_edge = u_min if sgn_u < 0 else u_max
        # Outer freestanding corner pier (1.0m x 1.08m) on brick plinth base collar (6p8_c_15)
        add_uv_box(bm, u_edge - sgn_u * 0.5 * outer_p, v_max - 0.54, outer_p + 0.12, 1.20, z_plaza - 0.02, z_plaza + 0.86, mat_idx=6)
        add_uv_box(bm, u_edge - sgn_u * 0.5 * outer_p, v_max - 0.54, outer_p, 1.08, z_plaza + 0.84, z_g2 - 0.02, mat_idx=0)
        # Inner tower pier (clear of central colonnade)
        u_in_c = u_edge - sgn_u * (outer_p + portal_w + 0.5 * inner_p)
        add_uv_box(bm, u_in_c, 0.5 * (v_max + (v_max - portal_depth)), inner_p - 0.04, portal_depth, z_plaza + 0.02, z_g2 - 0.02, mat_idx=0)
        # Portal ceiling slab & full-height gridded dark-green lobby curtain wall (6p8_c_15, tour_wk/f_023)
        u_port_c = u_edge - sgn_u * (outer_p + 0.5 * portal_w)
        add_uv_box(bm, u_port_c, 0.5 * (v_max + (v_max - portal_depth)), portal_w + 0.06, portal_depth - 0.04, z_g2 - 0.44, z_g2 - 0.04, mat_idx=0)
        add_uv_box(bm, u_port_c, v_max - portal_depth - 0.25, portal_w + 0.08, 0.50, z_plaza + 0.03, z_g2 - 0.43, mat_idx=0)
        add_uv_box(bm, u_port_c, v_max - portal_depth + 0.02, portal_w - 0.18, 0.08, z_plaza + 0.10, z_g2 - 0.46, mat_idx=1)
        for m_k in range(4):
            mu = u_port_c - 0.5 * (portal_w - 0.20) + (portal_w - 0.20) * (m_k / 3.0)
            add_uv_box(bm, mu, v_max - portal_depth + 0.05, 0.07, 0.10, z_plaza + 0.12, z_g2 - 0.48, mat_idx=2)
        for mz in (z_plaza + 2.40, z_plaza + 4.80, z_plaza + 7.10):
            add_uv_box(bm, u_port_c, v_max - portal_depth + 0.05, portal_w - 0.22, 0.076, mz - 0.04, mz + 0.04, mat_idx=2)
        # Portal floor & rising white marble steps (strictly inside open portal bay!)
        add_uv_box(bm, u_port_c, v_max - 0.5 * portal_depth, portal_w + 0.04, portal_depth - 0.04, z_plaza - 0.06, z_plaza + 0.04, mat_idx=8)
        for st_i in range(6):
            sv_st = v_max - 1.6 - st_i * 0.42
            add_uv_box(bm, u_port_c, sv_st, portal_w - 0.10, 0.44, z_plaza + 0.01 + st_i * 0.02, z_plaza + 0.16 + st_i * 0.15, mat_idx=8)
        u_cheek = u_edge - sgn_u * (outer_p + portal_w + 0.02)
        for wz0, wz1 in ((z_plaza + 1.25, z_plaza + 3.20), (z_plaza + 4.80, z_plaza + 6.90)):
            add_uv_box(bm, u_cheek, v_max - 2.30, 0.14, 1.35, wz0, wz1, mat_idx=1)
        if sgn_u < 0:
            # Signature black "C" sign plaque mounted on WEST (-u) outer corner pier facing Central Ave (tour_wk/f_023)
            add_uv_box(bm, u_min - 0.03, v_max - 0.54, 0.06, 0.72, z_plaza + 2.40, z_plaza + 3.22, mat_idx=2)
            add_uv_box(bm, u_min - 0.06, v_max - 0.54, 0.04, 0.46, z_plaza + 2.54, z_plaza + 3.08, mat_idx=8)

    # 8 Paired G+L1 Colonnade Bays = 16 Full-Height Vertical Slits (matching drone_wm8/f_020 & walk_6p8/f_024)
    n_pairs = 8
    pair_pitch = center_span / float(n_pairs)  # ~5.6875 m per paired bay
    pier_big_w = 1.46
    pier_mid_w = 0.48
    slit_w = 0.5 * (pair_pitch - pier_big_w - pier_mid_w)  # ~1.87 m per dark slit
    # Continuous low brick/stucco dado (0.44m) & clean top L2 floor fascia (0.38m) -> NO thick upper spandrel band!
    add_uv_box(bm, uc, v_max - 0.66, center_span + 0.08, 1.24, z_plaza + 0.036, z_plaza + 0.46, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.66, center_span + 0.08, 1.24, z_g2 - 0.38, z_g2 - 0.028, mat_idx=0)
    for bp_i in range(n_pairs):
        bp_u0 = u_c0 + bp_i * pair_pitch
        bp_uc = bp_u0 + 0.5 * pair_pitch
        if bp_i > 0:
            add_uv_box(bm, bp_u0, v_max - 0.66, pier_big_w, 1.32, z_plaza + 0.012, z_g2 - 0.018, mat_idx=0)
        # Thin central divider pier splitting each pair into 2 vertical slits
        add_uv_box(bm, bp_uc, v_max - 0.68, pier_mid_w, 1.26, z_plaza + 0.024, z_g2 - 0.022, mat_idx=0)
        for s_off in (-0.5 * (slit_w + pier_mid_w), 0.5 * (slit_w + pier_mid_w)):
            su_slit = bp_uc + s_off
            add_uv_box(bm, su_slit, v_max - 1.15, slit_w + 0.04, 0.06, z_plaza + 0.44, z_g2 - 0.36, mat_idx=1)
            add_uv_box(bm, su_slit, v_max - 1.10, slit_w + 0.08, 0.10, 0.5 * (z_plaza + z_g2) - 0.05, 0.5 * (z_plaza + z_g2) + 0.05, mat_idx=2)

    # 2. Level 2 (z_g2 -> z_l2_top = 14.02m): Central Recessed Terrace (3.6m) + Corner Open Loggias
    v_l2_wall = v_max - l2_rec
    add_uv_box(bm, uc, 0.5 * (core_v0 + (v_l2_wall - 0.25)), core_u_w, (v_l2_wall - 0.25) - core_v0, z_g2 + 0.03, z_l2_top - 0.04, mat_idx=0)
    add_uv_box(bm, uc, 0.5 * (v_l2_wall - 0.35 + v_max), center_span + 0.04, l2_rec + 0.35, z_g2 - 0.015, z_g2 + 0.24, mat_idx=0)
    for b in range(15):
        bu = u_c0 + (b + 0.5) * pitch_15
        _add_clean_window_bay(bm, '+v', bu, v_l2_wall, pitch_15, 0.45, z_g2 + 0.21, z_l2_top - 0.02,
                              win_w=2.35, win_h=2.90, win_sill=0.23, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=2, add_sill_trim=False)

    for sgn_u in (-1.0, 1.0):
        u_edge = u_min if sgn_u < 0 else u_max
        u_port_c = u_edge - sgn_u * (outer_p + 0.5 * portal_w)
        u_in_c = u_edge - sgn_u * (outer_p + portal_w + 0.5 * inner_p)
        add_uv_box(bm, u_edge - sgn_u * 0.5 * tower_w, v_max - 2.30, tower_w - 0.04, 4.60, z_g2 - 0.01, z_g2 + 0.24, mat_idx=0)
        add_uv_box(bm, u_edge - sgn_u * 0.5 * outer_p, v_max - 0.45, outer_p, 0.90, z_g2 + 0.22, z_l2_top - 0.02, mat_idx=0)
        add_uv_box(bm, u_in_c, v_max - 2.30, inner_p - 0.04, 4.60, z_g2 + 0.22, z_l2_top - 0.02, mat_idx=0)
        add_uv_box(bm, u_port_c, v_max - 0.35, portal_w + 0.06, 0.66, z_g2 + 0.22, z_g2 + 0.95, mat_idx=0)
        add_uv_box(bm, u_port_c, v_max - 0.35, portal_w + 0.06, 0.66, z_l2_top - 1.05, z_l2_top - 0.02, mat_idx=0)
        add_uv_box(bm, u_port_c, v_max - 4.10, portal_w + 0.06, 0.14, z_g2 + 0.22, z_l2_top - 0.20, mat_idx=1)

    # 3. Levels 3 & 4 (z_l2_top -> z_l4_top = 22.87m):
    v_l34 = v_max - l34_rec
    add_uv_box(bm, uc, 0.5 * (core_v0 + (v_l34 - 0.25)), core_u_w, (v_l34 - 0.25) - core_v0, z_l2_top + 0.03, z_l4_top - 0.58, mat_idx=0)
    for b in range(15):
        bu = u_c0 + (b + 0.5) * pitch_15
        _add_clean_window_bay(bm, '+v', bu, v_l34, pitch_15, 0.45, z_l2_top + 0.01, z_l3_top - 0.02,
                              win_w=1.82, win_h=2.05, win_sill=1.15, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
        _add_clean_window_bay(bm, '+v', bu, v_l34, pitch_15, 0.45, z_l3_top + 0.01, z_l4_top - 0.51,
                              win_w=1.82, win_h=2.05, win_sill=1.15, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)

    for sgn_u in (-1.0, 1.0):
        u_edge = u_min if sgn_u < 0 else u_max
        u_port_c = u_edge - sgn_u * (outer_p + 0.5 * portal_w)
        u_in_c = u_edge - sgn_u * (outer_p + portal_w + 0.5 * inner_p)
        u_tw_c = u_edge - sgn_u * 0.5 * tower_w
        # L3 floor terrace deck & open wrap-around L3 corner terrace parapet (behind L3 corner canopy, walk_6p8/f_024!)
        add_uv_box(bm, u_tw_c, v_max - 2.30, tower_w - 0.04, 4.60, z_l2_top - 0.01, z_l2_top + 0.24, mat_idx=0)
        add_uv_box(bm, u_tw_c, v_max - 0.25, tower_w - 0.06, 0.42, z_l2_top + 0.22, z_l2_top + 0.92, mat_idx=0)
        add_uv_box(bm, u_edge - sgn_u * 0.25, v_max - 2.30, 0.42, 4.10, z_l2_top + 0.22, z_l2_top + 0.92, mat_idx=0)
        add_uv_box(bm, u_tw_c, v_max - 4.42, tower_w - 0.04, 0.45, z_l2_top + 0.22, z_l3_top - 0.02, mat_idx=0)
        add_uv_box(bm, u_port_c, v_max - 4.18, 2.40, 0.14, z_l2_top + 0.28, z_l2_top + 2.80, mat_idx=1)
        add_uv_box(bm, u_edge - sgn_u * (tower_w - 0.22), 0.5 * (v_l34 + (v_max - 4.20)), 0.44, 2.24, z_l2_top + 0.22, z_l3_top - 0.02, mat_idx=0)

        # L4 corner slab, outer column at v_l34, open wrap-around L4 corner loggia (+v AND -u/+u!), and inner-tower window
        add_uv_box(bm, u_tw_c, v_max - 2.30, tower_w - 0.04, 4.60, z_l3_top - 0.01, z_l3_top + 0.24, mat_idx=0)
        add_uv_box(bm, u_edge - sgn_u * 0.5 * outer_p, v_l34 - 0.45, outer_p, 0.90, z_l3_top + 0.22, z_l4_top - 0.56, mat_idx=0)
        add_uv_box(bm, u_port_c, v_l34 - 0.22, portal_w + 0.06, 0.40, z_l3_top + 0.22, z_l3_top + 0.95, mat_idx=0)
        add_uv_box(bm, u_edge - sgn_u * 0.22, 0.5 * ((v_max - 4.35) + (v_l34 - 0.90)), 0.38, (v_l34 - 0.90) - (v_max - 4.35), z_l3_top + 0.22, z_l3_top + 0.95, mat_idx=0)
        add_uv_box(bm, u_port_c, v_max - 4.35, portal_w + 0.06, 0.40, z_l3_top + 0.22, z_l4_top - 0.56, mat_idx=0)
        _add_clean_window_bay(bm, '+v', u_in_c, v_l34, inner_p - 0.04, 0.45, z_l3_top + 0.01, z_l4_top - 0.51,
                              win_w=1.22, win_h=2.05, win_sill=1.15, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)

    # Projecting L4 Overhanging Cornice Band (bold +1.45m cantilever on West l93_003/3am_019, +0.48m N/S)
    add_uv_box(bm, uc - 0.48, vc, su + 1.92, sv + 0.96, z_l4_top - 0.55, z_l4_top - 0.01, mat_idx=0)

    # 4. Levels 5, 6, 7 (z_l4_top -> z_l7_top = 34.62m):
    # Central core restricted strictly to central span [u_c0, u_c1] & recessed between South v_s57 and North v_l57
    v_l57 = v_max - l57_rec
    v_s57 = v_min + l57_rec
    fl_h = (z_l7_top - 0.50 - z_l4_top) / 3.0
    add_uv_box(bm, uc, 0.5 * ((v_s57 + 0.25) + (v_l57 - 0.25)), center_span - 0.08, (v_l57 - 0.25) - (v_s57 + 0.25), z_l4_top - 0.02, z_l7_top - 0.44, mat_idx=0)

    # Flanking Corner Towers (L5-L7): open North balconies on +v, SOLID West/East return walls + punched windows (l93_003), SOLID South towers!
    for sgn_u in (-1.0, 1.0):
        u_edge = u_min if sgn_u < 0 else u_max
        u_port_c = u_edge - sgn_u * (outer_p + 0.5 * portal_w)
        u_in_c = u_edge - sgn_u * (outer_p + portal_w + 0.5 * inner_p)
        side_dir = '-u' if sgn_u < 0 else '+u'
        add_uv_box(bm, u_in_c, 0.5 * ((v_min + 0.35) + (v_max - 0.30)), inner_p - 0.10, (v_max - 0.30) - (v_min + 0.35), z_l4_top - 0.03, z_l7_top - 0.46, mat_idx=0)
        add_uv_box(bm, u_edge - sgn_u * 0.5 * outer_p, v_max - 0.55, outer_p, 1.10, z_l4_top + 0.01, z_l7_top - 0.50, mat_idx=0)
        add_uv_box(bm, u_port_c, 0.5 * ((v_min + 0.35) + (v_max - 4.40)), portal_w - 0.06, (v_max - 4.40) - (v_min + 0.35), z_l4_top - 0.03, z_l7_top - 0.46, mat_idx=0)
        for fl in range(3):
            fz0 = z_l4_top + fl * fl_h
            fz1 = fz0 + fl_h - 0.015
            # Open wrap-around North & West/East corner balconies (l93_003, px1_006, frame_020: sky visible through corners!)
            _add_clean_window_bay(bm, '+v', u_in_c, v_max, inner_p - 0.04, 0.45, fz0, fz1,
                                  win_w=1.22, win_h=2.05, win_sill=0.85, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
            add_uv_box(bm, u_port_c, v_max - 2.20, portal_w + 0.04, 4.40, fz0 + 0.005, fz0 + 0.24, mat_idx=0)
            add_uv_box(bm, u_port_c, v_max - 0.20, portal_w + 0.04, 0.40, fz0 + 0.22, fz0 + 0.72, mat_idx=0)
            add_uv_box(bm, u_edge - sgn_u * 0.20, v_max - 2.75, 0.36, 3.30, fz0 + 0.22, fz0 + 0.72, mat_idx=0)
            add_uv_box(bm, u_port_c, v_max - 4.38, 1.80, 0.12, fz0 + 0.28, fz1 - 0.48, mat_idx=1)
            # South SW/SE solid tower front windows (bq_004)
            _add_clean_window_bay(bm, '-v', u_in_c, v_min, inner_p - 0.04, 0.45, fz0, fz1,
                                  win_w=1.22, win_h=2.05, win_sill=0.85, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
            add_uv_box(bm, u_port_c, v_min + 0.32, portal_w - 0.04, 0.64, fz0 + 0.005, fz1, mat_idx=0)
            # Continuous solid SW/SE corner pier overlaps cleanly inside floor parapet without per-floor vertical split seams
        add_uv_box(bm, u_edge - sgn_u * 0.5 * outer_p, v_min + 0.55, outer_p, 1.10, z_l4_top + 0.01, z_l7_top - 0.50, mat_idx=0)
        # North & South Tower top parapet crowns
        add_uv_box(bm, u_edge - sgn_u * 0.5 * tower_w, v_max - 2.20, tower_w - 0.04, 4.40, z_l7_top - 0.50, z_l7_top, mat_idx=0)
        add_uv_box(bm, u_edge - sgn_u * 0.5 * tower_w, v_min + 1.50, tower_w - 0.04, 3.00, z_l7_top - 0.50, z_l7_top, mat_idx=0)

    # Central Recessed Upper Span (BOTH North +v AND South -v verified in wm8_020 & bq_004!)
    for f_dir, v_cent, sgn_f in (('+v', v_l57, 1.0), ('-v', v_s57, -1.0)):
        for b in range(15):
            bu = u_c0 + (b + 0.5) * pitch_15
            if b in (0, 1, 2, 6, 7, 8, 12, 13, 14):
                for fl in range(3):
                    fz0 = z_l4_top + fl * fl_h
                    _add_clean_window_bay(bm, f_dir, bu, v_cent, pitch_15, 0.45, fz0, fz0 + fl_h - 0.015,
                                          win_w=1.88, win_h=2.05, win_sill=0.85, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
        _add_curtain_wall_3x3(bm, u_c0 + 4.5 * pitch_15, v_cent, 3.0 * pitch_15 - 0.04, z_l4_top + 0.10, z_l7_top - 0.60, 0, 2, 1, face_dir=f_dir)
        _add_curtain_wall_3x3(bm, u_c0 + 10.5 * pitch_15, v_cent, 3.0 * pitch_15 - 0.04, z_l4_top + 0.10, z_l7_top - 0.60, 0, 2, 1, face_dir=f_dir)
        for grp_start in (0, 6, 12):
            for k_f in range(4):
                fu = u_c0 + (grp_start + k_f) * pitch_15
                add_uv_box(bm, fu, v_cent + sgn_f * 0.68, 0.26, 1.50, z_l4_top + 0.01, z_l7_top - 0.52, mat_idx=0)
        # Continuous L7 deep overhanging roof brow across all 15 central bays (walk_6p8/f_024, frame_020!)
        add_uv_box(bm, uc, v_cent + sgn_f * 0.62, center_span + 0.30, 1.60, z_l7_top - 0.54, z_l7_top - 0.02, mat_idx=0)

    # 5. Asymmetric WEST (-u = -72.17) Facade (deep 2.85m recessed open galleries on w_bay2 & w_bay3 per l93_003!)
    w_bay2_v0, w_bay2_v1 = -70.8, -61.4
    w_bay3_v0, w_bay3_v1 = -79.0, -72.0
    w_shaft_v0, w_shaft_v1 = v_min + 1.14, -79.0

    for z_fl0, z_fl1 in ((z_g2, z_l2_top), (z_l2_top, z_l3_top)):
        add_uv_box(bm, u_min + 0.40, -60.40, 0.80, 2.00, z_fl0 + 0.005, z_fl1 - 0.015, mat_idx=0)
        add_uv_box(bm, u_min + 0.40, -71.40, 0.80, 1.20, z_fl0 + 0.005, z_fl1 - 0.015, mat_idx=0)
        _add_clean_window_bay(bm, '-u', u_min, -66.1, 9.36, 0.64, z_fl0 + 0.005, z_fl1 - 0.015,
                              win_w=6.80, win_h=2.20, win_sill=0.95, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=4)
        _add_clean_window_bay(bm, '-u', u_min, 0.5 * (w_shaft_v0 + w_shaft_v1), w_shaft_v1 - w_shaft_v0 - 0.06, 0.64, z_fl0 + 0.005, z_fl1 - 0.015,
                              win_w=1.50, win_h=1.95, win_sill=0.95, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
        add_uv_box(bm, u_min + 0.40, -75.5, 0.80, 6.96, z_fl0 + 0.005, z_fl1 - 0.015, mat_idx=0)

    west_upper_floors = [(z_l3_top, z_l4_top - 0.50)] + [(z_l4_top + fl * fl_h, z_l4_top + (fl + 1) * fl_h - 0.015) for fl in range(3)]
    for z_fl0, z_fl1 in west_upper_floors:
        add_uv_box(bm, u_min + 3.05, -70.0, 0.65, 21.4, z_fl0 + 0.052, z_fl1 - 0.065, mat_idx=0)
        add_uv_box(bm, u_min + 1.45, -60.40, 2.90, 2.00, z_fl0 - 0.005, z_fl1 - 0.005, mat_idx=0)
        add_uv_box(bm, u_min + 1.45, -71.40, 2.90, 1.20, z_fl0 - 0.005, z_fl1 - 0.005, mat_idx=0)
        for bv0, bv1 in ((w_bay2_v0, w_bay2_v1), (w_bay3_v0, w_bay3_v1)):
            add_uv_box(bm, u_min + 1.44, 0.5 * (bv0 + bv1), 2.88, (bv1 - bv0) + 0.04, z_fl0 + 0.015, z_fl0 + 0.24, mat_idx=0)
            add_uv_box(bm, u_min + 0.18, 0.5 * (bv0 + bv1), 0.36, (bv1 - bv0) + 0.04, z_fl0 + 0.22, z_fl0 + 0.72, mat_idx=0)
            add_uv_box(bm, u_min + 2.74, 0.5 * (bv0 + bv1), 0.14, (bv1 - bv0) - 0.16, z_fl0 + 0.24, z_fl1 - 0.18, mat_idx=1)
        _add_clean_window_bay(bm, '-u', u_min, 0.5 * (w_shaft_v0 + w_shaft_v1), w_shaft_v1 - w_shaft_v0 - 0.06, 0.64, z_fl0 + 0.005, z_fl1,
                              win_w=1.55, win_h=1.85, win_sill=0.95, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)

    # 6. Asymmetric EAST (+u = -9.47) Facade (4 split G/L1 + L2-L4 windows + TWO deep L5-L7 gallery stacks per frame_024!)
    e_bay1_v0, e_bay1_v1 = -80.2, -71.2
    e_bay2_v0, e_bay2_v1 = -69.8, -61.4
    e_south_v0, e_south_v1 = v_min + 1.14, -71.0
    e_south_len = e_south_v1 - e_south_v0
    z_g_split = 0.5 * (z_plaza + z_g2)

    for b_e in range(4):
        bv_e = e_south_v0 + (b_e + 0.5) * (e_south_len / 4.0)
        _add_clean_window_bay(bm, '+u', u_max, bv_e, e_south_len / 4.0 - 0.02, 0.64, z_plaza + 0.012, z_g_split - 0.01,
                              win_w=0.95, win_h=2.55, win_sill=0.95, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
        _add_clean_window_bay(bm, '+u', u_max, bv_e, e_south_len / 4.0 - 0.02, 0.64, z_g_split + 0.01, z_g2 - 0.02,
                              win_w=0.95, win_h=2.55, win_sill=0.95, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
    for z_fl0, z_fl1 in ((z_g2, z_l2_top), (z_l2_top, z_l3_top), (z_l3_top, z_l4_top - 0.50)):
        add_uv_box(bm, u_max - 3.10, -65.6, 0.65, 11.4, z_fl0 + 0.052, z_fl1 - 0.065, mat_idx=0)
        add_uv_box(bm, u_max - 1.45, -60.40, 2.90, 2.00, z_fl0 - 0.005, z_fl1 - 0.005, mat_idx=0)
        add_uv_box(bm, u_max - 1.45, -70.4, 2.90, 1.20, z_fl0 - 0.005, z_fl1 - 0.005, mat_idx=0)
        add_uv_box(bm, u_max - 1.44, 0.5 * (e_bay2_v0 + e_bay2_v1), 2.88, (e_bay2_v1 - e_bay2_v0) + 0.04, z_fl0 + 0.015, z_fl0 + 0.24, mat_idx=0)
        add_uv_box(bm, u_max - 0.18, 0.5 * (e_bay2_v0 + e_bay2_v1), 0.36, (e_bay2_v1 - e_bay2_v0) + 0.04, z_fl0 + 0.22, z_fl0 + 0.72, mat_idx=0)
        add_uv_box(bm, u_max - 2.74, 0.5 * (e_bay2_v0 + e_bay2_v1), 0.14, (e_bay2_v1 - e_bay2_v0) - 0.16, z_fl0 + 0.24, z_fl1 - 0.18, mat_idx=1)
        for b_e in range(4):
            bv_e = e_south_v0 + (b_e + 0.5) * (e_south_len / 4.0)
            _add_clean_window_bay(bm, '+u', u_max, bv_e, e_south_len / 4.0 - 0.02, 0.64, z_fl0 + 0.005, z_fl1 - 0.015,
                                  win_w=0.92, win_h=2.25, win_sill=0.85, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)

    for fl in range(3):
        fz0 = z_l4_top + fl * fl_h
        fz1 = fz0 + fl_h - 0.015
        add_uv_box(bm, u_max - 3.05, -71.0, 0.65, 22.0, fz0 + 0.052, fz1 - 0.065, mat_idx=0)
        add_uv_box(bm, u_max - 1.45, -60.40, 2.90, 2.00, fz0 - 0.005, fz1 - 0.005, mat_idx=0)
        add_uv_box(bm, u_max - 1.45, -70.5, 2.90, 1.30, fz0 - 0.005, fz1 - 0.005, mat_idx=0)
        add_uv_box(bm, u_max - 1.45, -80.9, 2.90, 1.35, fz0 - 0.005, fz1 - 0.005, mat_idx=0)
        for eb0, eb1 in ((e_bay1_v0, e_bay1_v1), (e_bay2_v0, e_bay2_v1)):
            add_uv_box(bm, u_max - 1.44, 0.5 * (eb0 + eb1), 2.88, (eb1 - eb0) + 0.04, fz0 + 0.015, fz0 + 0.24, mat_idx=0)
            add_uv_box(bm, u_max - 0.18, 0.5 * (eb0 + eb1), 0.36, (eb1 - eb0) + 0.04, fz0 + 0.22, fz0 + 0.72, mat_idx=0)
            add_uv_box(bm, u_max - 2.74, 0.5 * (eb0 + eb1), 0.14, (eb1 - eb0) - 0.16, fz0 + 0.24, fz1 - 0.18, mat_idx=1)

    # 7. Documented SOUTH (-v = -82.73) Lower Tiers (G+L1..L4: 15 central bays aligned under L5-L7 + solid SW/SE bays, bq_004)
    for z_fl0, z_fl1, ww, wh, ws in (
        (z_plaza + 0.015, z_g2 - 0.025, 1.75, 2.20, 4.30),
        (z_g2 + 0.005, z_l2_top - 0.015, 1.75, 2.00, 1.05),
        (z_l2_top + 0.005, z_l3_top - 0.015, 1.75, 2.00, 1.15),
        (z_l3_top + 0.005, z_l4_top - 0.515, 1.75, 2.00, 1.15),
    ):
        for b in range(15):
            bu_s = u_c0 + (b + 0.5) * pitch_15
            _add_clean_window_bay(bm, '-v', bu_s, v_min, pitch_15, 0.64, z_fl0, z_fl1,
                                  win_w=ww, win_h=wh, win_sill=ws, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
        for sgn_u in (-1.0, 1.0):
            u_edge = u_min if sgn_u < 0 else u_max
            u_port_c = u_edge - sgn_u * (outer_p + 0.5 * portal_w)
            u_in_c = u_edge - sgn_u * (outer_p + portal_w + 0.5 * inner_p)
            _add_clean_window_bay(bm, '-v', u_in_c, v_min, inner_p - 0.04, 0.64, z_fl0, z_fl1,
                                  win_w=1.22, win_h=wh, win_sill=ws, mat_wall=0, mat_frame=2, mat_glass=1, n_panes=1)
            add_uv_box(bm, u_port_c, v_min + 0.32, portal_w - 0.04, 0.64, z_fl0, z_fl1, mat_idx=0)
            add_uv_box(bm, u_edge - sgn_u * 0.5 * (outer_p - 0.02), v_min + 0.55, outer_p - 0.02, 1.10, z_fl0, z_fl1, mat_idx=0)

    # 8. Main Roof Deck & South Parapet Rim (between South v_s57 and North v_l57)
    add_uv_box(bm, uc, 0.5 * (v_s57 + v_l57), su - 2.0 * tower_w + 0.12, v_l57 - v_s57, z_l7_top - 0.50, z_l7_top - 0.12, mat_idx=0)
    for sgn_u in (-1.0, 1.0):
        u_edge = u_min if sgn_u < 0 else u_max
        add_uv_box(bm, u_edge - sgn_u * 0.5 * tower_w, 0.5 * (v_min + (v_max - 4.40)), tower_w - 0.08, (v_max - 4.40) - v_min - 0.08,
                   z_l7_top - 0.48, z_l7_top - 0.10, mat_idx=0)

    obj_shell = _compact_finalize(
        bm, "Block_C_Computing", col_ext, mat_list,
        confidence="Measured",
        sources=params["sources"],
        notes="Phase 5 reconstructed Block C primary shell: 17-bay G+L1 colonnade, 15-module L3-L7 grid, open NW/NE portals, asymmetric West & East facades, conservative South rear."
    )

    # =========================================================================
    # OBJECT 2: Block_C_Terraces_Canopies (Trusses, L2/L3 Awnings, Railings, Sunshades)
    # =========================================================================
    bm_tc = bmesh.new()

    perg_cfg = params["north_cafeteria_pergola"]
    pu0, pu1 = perg_cfg["u_min"], perg_cfg["u_max"]
    pv_front = perg_cfg["v_max"]
    z_perg = z_plaza + perg_cfg["pergola_h_m"]
    n_trusses = bays["diagonal_trusses"]
    for t_idx in range(n_trusses):
        tu = pu0 + (pu1 - pu0) * (t_idx / float(n_trusses - 1))
        # Tall post 0.16m square extending 4cm above top chord & anchored into plaza
        add_uv_box(bm_tc, tu, pv_front, 0.16, 0.16, z_plaza - 0.04, z_perg + 0.40, mat_idx=3)
        z_wall_top = z_g2 + 0.32
        z_wall_bot = z_wall_top - 0.34
        z_post_top = z_perg + 0.34
        z_post_bot = z_perg + 0.02
        p_wt = uv_point_3d(tu, v_max - 0.12, z_wall_top)
        p_pt = uv_point_3d(tu, pv_front, z_post_top)
        p_wb = uv_point_3d(tu, v_max - 0.12, z_wall_bot)
        p_pb = uv_point_3d(tu, pv_front, z_post_bot)
        add_oriented_strut(bm_tc, p_pt, p_wt, 0.075, 0.075, mat_idx=3)
        add_oriented_strut(bm_tc, p_pb, p_wb, 0.075, 0.075, mat_idx=3)
        n_w = 7
        for wi in range(n_w):
            t0, t1 = wi / float(n_w), (wi + 1) / float(n_w)
            pa = p_pt.lerp(p_wt, t0) if (wi % 2 == 0) else p_pb.lerp(p_wb, t0)
            pb = p_pb.lerp(p_wb, t1) if (wi % 2 == 0) else p_pt.lerp(p_wt, t1)
            add_oriented_strut(bm_tc, pa, pb, 0.048, 0.048, mat_idx=3)
            add_oriented_strut(bm_tc, p_pb.lerp(p_wb, t0), p_pt.lerp(p_wt, t0), 0.042, 0.042, mat_idx=3)

    # 2. L2 Central Shallow Sloped Slatted Awning (15 bays, 8 slim posts matching grid!) & Railing
    _add_sloped_solid_canopy(
        bm_tc, u_c0 + 0.15, u_c1 - 0.15,
        v_back=v_l2_wall - 0.06, v_front=v_max + 0.25,
        z_back=z_l2_top - 0.12, z_front=z_l2_top - 0.62,
        thick=0.045, n_bays=15, mat_canopy=3, mat_steel=4,
        z_post_bot=z_g2 + 0.22, include_front_posts=True, include_rafters=True, post_step=2,
    )
    _add_steel_railing_uv(bm_tc, u_c0 + 0.20, u_c1 - 0.20, v_max - 0.15, v_max - 0.15,
                          z_g2 + 0.24, height=0.88, n_bars=2, n_posts=16, mat_idx=4)

    for sgn_u in (-1.0, 1.0):
        u_edge = u_min if sgn_u < 0 else u_max
        u_t0 = min(u_edge, u_edge - sgn_u * tower_w) + 0.18
        u_t1 = max(u_edge, u_edge - sgn_u * tower_w) - 0.18
        u_port_a = min(u_edge - sgn_u * outer_p, u_edge - sgn_u * (outer_p + portal_w)) + 0.04
        u_port_b = max(u_edge - sgn_u * outer_p, u_edge - sgn_u * (outer_p + portal_w)) - 0.04

        _add_steel_railing_uv(bm_tc, u_port_a, u_port_b, v_max - 0.35, v_max - 0.35,
                              z_g2 + 0.95, height=0.32, n_bars=1, n_posts=4, mat_idx=4)
        # L3 NW & NE open wrap-around corner terrace canopies supported on solid L3 parapet + slim posts
        _add_sloped_solid_canopy(
            bm_tc, u_t0, u_t1,
            v_back=v_max - 4.25, v_front=v_max + 0.28,
            z_back=z_l3_top - 0.12, z_front=z_l3_top - 0.64,
            thick=0.045, n_bays=2, mat_canopy=3, mat_steel=4,
            z_post_bot=z_l2_top + 0.90, include_front_posts=True, include_rafters=True,
        )
        _add_steel_railing_uv(bm_tc, u_t0 + 0.05, u_t1 - 0.05, v_max - 0.25, v_max - 0.25,
                              z_l2_top + 0.92, height=0.25, n_bars=1, n_posts=5, mat_idx=4)
        _add_steel_railing_uv(bm_tc, u_edge - sgn_u * 0.25, u_edge - sgn_u * 0.25, v_max - 4.10, v_max - 0.36,
                              z_l2_top + 0.92, height=0.25, n_bars=1, n_posts=3, mat_idx=4)

        _add_steel_railing_uv(bm_tc, u_port_a, u_port_b, v_l34 - 0.22, v_l34 - 0.22,
                              z_l3_top + 0.95, height=0.26, n_bars=1, n_posts=4, mat_idx=4)
        _add_steel_railing_uv(bm_tc, u_edge - sgn_u * 0.22, u_edge - sgn_u * 0.22, v_max - 4.25, v_l34 - 0.94,
                              z_l3_top + 0.95, height=0.26, n_bars=1, n_posts=3, mat_idx=4)
        for fl in range(3):
            fz0 = z_l4_top + fl * fl_h
            _add_steel_railing_uv(bm_tc, u_port_a, u_port_b, v_max - 0.20, v_max - 0.20,
                                  fz0 + 0.72, height=0.26, n_bars=1, n_posts=4, mat_idx=4)
            _add_steel_railing_uv(bm_tc, u_edge - sgn_u * 0.20, u_edge - sgn_u * 0.20, v_max - 4.30, v_max - 1.18,
                                  fz0 + 0.72, height=0.26, n_bars=1, n_posts=3, mat_idx=4)

    for z_fl0 in [z_l3_top] + [z_l4_top + fl * fl_h for fl in range(3)]:
        for bv0, bv1 in ((w_bay2_v0, w_bay2_v1), (w_bay3_v0, w_bay3_v1)):
            _add_steel_railing_uv(bm_tc, u_min + 0.18, u_min + 0.18, bv0 + 0.05, bv1 - 0.05,
                                  z_fl0 + 0.72, height=0.24, n_bars=1, n_posts=5, mat_idx=4)
    for z_fl0 in [z_g2, z_l2_top, z_l3_top]:
        _add_steel_railing_uv(bm_tc, u_max - 0.18, u_max - 0.18, e_bay2_v0 + 0.05, e_bay2_v1 - 0.05,
                              z_fl0 + 0.72, height=0.24, n_bars=1, n_posts=5, mat_idx=4)
    for z_fl0 in [z_l4_top + fl * fl_h for fl in range(3)]:
        for eb0, eb1 in ((e_bay1_v0, e_bay1_v1), (e_bay2_v0, e_bay2_v1)):
            _add_steel_railing_uv(bm_tc, u_max - 0.18, u_max - 0.18, eb0 + 0.05, eb1 - 0.05,
                                  z_fl0 + 0.72, height=0.24, n_bars=1, n_posts=5, mat_idx=4)

    # 5. Twin L7 Curtain-Wall Slatted Pergola Sunshade Canopies cleanly below L7 brow (-0.54m) & CW mullion (-0.72m)
    for cw_start in (3, 9):
        cu0 = u_c0 + cw_start * pitch_15 + 0.10
        cu1 = cu0 + 3.0 * pitch_15 - 0.20
        _add_sloped_solid_canopy(
            bm_tc, cu0, cu1,
            v_back=v_l57 - 0.02, v_front=v_l57 + 1.44,
            z_back=z_l7_top - 0.60, z_front=z_l7_top - 0.76,
            thick=0.045, n_bays=3, mat_canopy=3, mat_steel=4,
            include_front_posts=False, include_rafters=True, open_louvers=6,
        )
        _add_sloped_solid_canopy(
            bm_tc, cu0, cu1,
            v_back=v_s57 + 0.02, v_front=v_s57 - 1.44,
            z_back=z_l7_top - 0.60, z_front=z_l7_top - 0.76,
            thick=0.045, n_bays=3, mat_canopy=3, mat_steel=4,
            include_front_posts=False, include_rafters=True, open_louvers=6,
        )

    obj_tc = _compact_finalize(
        bm_tc, "Block_C_Terraces_Canopies", col_ext, mat_list,
        confidence="Measured",
        sources=["VID-01 (wm8_020)", "VID-07 (3am_004)", "VID-08 (px1_006)", "VID-04 (bq_004)"],
        notes="11 open twin-chord diagonal lattice trusses, L2 & L3 sloped awnings, L7 curtain sunshades, and balcony railings."
    )

    # =========================================================================
    # OBJECT 3: Block_C_Roof_Structures (Open-North L8 Penthouses, Flat Parapets, Skylights, 4-Row Solar, South AC)
    # =========================================================================
    bm_rf = bmesh.new()

    # Flat continuous North & South roof parapet rims (ZERO crenellations on North skyline, frame_020!)
    add_uv_box(bm_rf, uc, v_l57 - 0.18, center_span + 0.10, 0.32, z_l7_top - 0.16, z_l7_top + 0.36, mat_idx=0)
    add_uv_box(bm_rf, uc, v_s57 + 0.18, center_span + 0.10, 0.32, z_l7_top - 0.16, z_l7_top + 0.36, mat_idx=0)

    pent_solid_v0, pent_solid_v1 = v_min + 0.54, -69.50
    for sgn_u in (-1.0, 1.0):
        u_edge = u_min if sgn_u < 0 else u_max
        u_tw_c = u_edge - sgn_u * 0.5 * tower_w
        u_in_c = u_edge - sgn_u * (outer_p + portal_w + 0.5 * inner_p)
        u_open_in = u_edge - sgn_u * (tower_w - 0.45)

        # Solid South/center penthouse room with open side alcove doorway (bq_09.jpg!) + West/East open gallery bays
        add_uv_box(bm_rf, u_in_c, 0.5 * (pent_solid_v0 + pent_solid_v1), inner_p - 0.16, (pent_solid_v1 - pent_solid_v0) - 0.12, z_l7_top - 0.18, z_pent_top - 0.38, mat_idx=0)
        # Carve recessed alcove doorway facing center roof on West & East penthouses (bq_09)
        add_uv_box(bm_rf, u_open_in + sgn_u * 0.25, -73.0, 0.24, 3.20, z_l7_top - 0.16, z_pent_top - 0.50, mat_idx=2)
        # North section (-69.5 .. v_max): Open-sided L8 roof terrace gallery on West/East & open NW/NE corner!
        add_uv_box(bm_rf, u_edge - sgn_u * 0.5 * outer_p, v_max - 0.50, outer_p - 0.08, 0.96, z_l7_top - 0.22, z_pent_top - 0.22, mat_idx=0)
        add_uv_box(bm_rf, u_open_in, -61.5, 0.72, 16.0, z_l7_top - 0.18, z_pent_top - 0.38, mat_idx=0)
        add_uv_box(bm_rf, u_edge - sgn_u * 0.58, -60.38, 0.98, 2.04, z_l7_top - 0.18, z_pent_top - 0.38, mat_idx=0)
        add_uv_box(bm_rf, u_edge - sgn_u * 0.58, -71.0, 0.98, 1.30, z_l7_top - 0.18, z_pent_top - 0.38, mat_idx=0)
        add_uv_box(bm_rf, u_edge - sgn_u * 0.58, -81.0, 0.98, 3.10, z_l7_top - 0.18, z_pent_top - 0.38, mat_idx=0)
        # Open L8 gallery & corner parapets + stainless rails (matching l93_003 & frame_024)
        add_uv_box(bm_rf, u_tw_c, v_max - 0.22, tower_w - 0.24, 0.38, z_l7_top - 0.18, z_l7_top + 0.62, mat_idx=0)
        _add_steel_railing_uv(bm_rf, min(u_edge, u_edge - sgn_u * tower_w) + 0.22, max(u_edge, u_edge - sgn_u * tower_w) - 0.22,
                              v_max - 0.22, v_max - 0.22, z_l7_top + 0.62, height=0.28, n_bars=1, n_posts=5, mat_idx=4)
        add_uv_box(bm_rf, u_edge - sgn_u * 0.22, v_max - 2.75, 0.34, 3.20, z_l7_top - 0.18, z_l7_top + 0.62, mat_idx=0)
        _add_steel_railing_uv(bm_rf, u_edge - sgn_u * 0.22, u_edge - sgn_u * 0.22, v_max - 4.25, v_max - 1.15,
                              z_l7_top + 0.62, height=0.28, n_bars=1, n_posts=3, mat_idx=4)
        for bv0, bv1 in ((-70.0, -61.4), (-79.0, -72.0)):
            add_uv_box(bm_rf, u_edge - sgn_u * 0.22, 0.5 * (bv0 + bv1), 0.34, (bv1 - bv0) - 0.08, z_l7_top - 0.18, z_l7_top + 0.62, mat_idx=0)
            _add_steel_railing_uv(bm_rf, u_edge - sgn_u * 0.22, u_edge - sgn_u * 0.22, bv0 + 0.05, bv1 - 0.05,
                                  z_l7_top + 0.62, height=0.28, n_bars=1, n_posts=4, mat_idx=4)

        # Top L8 Penthouse Roof Slab (flush south, open gallery span north with slim ~0.35m eave overhang!)
        add_uv_box(bm_rf, u_tw_c, 0.5 * (pent_solid_v0 + (v_max + 0.32)), tower_w + 0.26, (v_max + 0.32) - pent_solid_v0,
                   z_pent_top - 0.42, z_pent_top - 0.02, mat_idx=0)
        add_solar_array(bm_rf, u_tw_c - 3.3, u_tw_c + 3.3, pent_solid_v0 + 1.2, pent_solid_v1 + 6.5,
                        z_pent_top + 0.02, row_spacing=2.2, panel_depth=1.55, tilt_deg=20, mat_pv=5, mat_steel=4, along_u=True)
        u_lad = u_edge - sgn_u * (tower_w + 0.15)
        for dv_l in (-0.25, 0.25):
            add_oriented_strut(bm_rf, uv_point_3d(u_lad - sgn_u * 0.90, -73.0 + dv_l, z_l7_top - 0.18),
                               uv_point_3d(u_lad, -73.0 + dv_l, z_pent_top + 0.05), 0.05, 0.05, mat_idx=4)
        for rg_i in range(1, 7):
            frac = rg_i / 7.0
            ru = (u_lad - sgn_u * 0.90) * (1.0 - frac) + u_lad * frac
            rz = (z_l7_top - 0.18) * (1.0 - frac) + (z_pent_top + 0.05) * frac
            add_oriented_strut(bm_rf, uv_point_3d(ru, -73.0 - 0.25, rz), uv_point_3d(ru, -73.0 + 0.25, rz), 0.032, 0.032, mat_idx=4)

    # 2. Two Raised Glazed Octagonal Roof Skylights (clear glass dome + slim curb, no solar collision!)
    for sk_u in (uc - 11.0, uc + 11.0):
        add_cylinder_uv(bm_rf, sk_u, vc - 0.6, 2.55, z_l7_top - 0.18, z_l7_top + 0.42, segs=8, mat_idx=0)
        add_cylinder_uv(bm_rf, sk_u, vc - 0.6, 2.45, z_l7_top + 0.36, z_l7_top + 0.50, segs=8, mat_idx=4)
        add_cylinder_uv(bm_rf, sk_u, vc - 0.6, 2.28, z_l7_top + 0.46, z_l7_top + 1.05, segs=8, mat_idx=9)

    # 3. 4 Distinct Non-Overlapping Racked PV Solar Rows on Main Roof cleanly bypassing both skylights (bq_09!)
    add_solar_array(bm_rf, u_c0 + 1.4, u_c1 - 1.4, v_s57 + 1.8, vc - 4.2,
                    z_l7_top - 0.16, row_spacing=2.40, panel_depth=1.60, tilt_deg=18, mat_pv=5, mat_steel=4, along_u=True)
    add_solar_array(bm_rf, u_c0 + 1.4, u_c1 - 1.4, vc + 2.8, v_l57 - 1.8,
                    z_l7_top - 0.16, row_spacing=2.40, panel_depth=1.60, tilt_deg=18, mat_pv=5, mat_steel=4, along_u=True)
    add_solar_array(bm_rf, uc - 7.4, uc + 7.4, vc - 3.0, vc + 1.8,
                    z_l7_top - 0.16, row_spacing=2.40, panel_depth=1.60, tilt_deg=18, mat_pv=5, mat_steel=4, along_u=True)
    add_solar_array(bm_rf, u_c0 + 1.4, uc - 14.4, vc - 3.0, vc + 1.8,
                    z_l7_top - 0.16, row_spacing=2.40, panel_depth=1.60, tilt_deg=18, mat_pv=5, mat_steel=4, along_u=True)
    add_solar_array(bm_rf, uc + 14.4, u_c1 - 1.4, vc - 3.0, vc + 1.8,
                    z_l7_top - 0.16, row_spacing=2.40, panel_depth=1.60, tilt_deg=18, mat_pv=5, mat_steel=4, along_u=True)

    # 4. South-Only Split AC Condenser Clusters (L7 south roof curb & L4 south ledge — ZERO battlements on North!)
    for i_ac in range(20):
        au = u_c0 + 1.0 + i_ac * ((center_span - 2.0) / 19.0)
        add_uv_box(bm_rf, au, v_s57 + 0.56, 0.72, 0.36, z_l7_top - 0.14, z_l7_top + 0.52, mat_idx=8)
    for i_ac in range(16):
        au = u_c0 + 1.2 + i_ac * ((center_span - 2.4) / 15.0)
        add_uv_box(bm_rf, au, v_s57 - 0.35, 0.72, 0.36, z_l4_top - 0.08, z_l4_top + 0.54, mat_idx=8)

    obj_rf = _compact_finalize(
        bm_rf, "Block_C_Roof_Structures", col_ext, mat_list,
        confidence="Measured",
        sources=["VID-04 (solar_bq/f_004, bq_11)", "VID-02 (l93_003)", "VID-07 (3am_019)"],
        notes="L8 open corner penthouses + canopies + ladders, 2 octagonal roof skylights, PV solar arrays, and L4/L7 AC condenser rows."
    )

    # =========================================================================
    # OBJECT 4: Block_C_BC_Bridge (Alley, Retaining Wall, NW Stairs & B-C Bridge)
    # =========================================================================
    bm_br = bmesh.new()
    alley_u = u_min - 3.41
    z_alley = z_plaza - 1.15

    # Lower B-C alley (v=[-81.8, -54.8], sunken z_alley=0.07m) & retaining wall separating upper Central Ave terrace
    add_uv_box(bm_br, alley_u, -68.3, 6.80, 27.0, z_alley - 0.45, z_alley, mat_idx=7)
    add_uv_box(bm_br, alley_u, -54.8, 6.80, 0.35, z_alley - 0.04, z_plaza + 0.10, mat_idx=0)
    _add_steel_railing_uv(bm_br, u_min - 6.75, u_min - 0.10, -54.8, -54.8, z_plaza + 0.10, height=1.00, n_bars=3, n_posts=5, mat_idx=4)

    add_uv_box(bm_br, u_min - 1.45, -56.4, 2.90, 3.2, z_alley - 0.05, z_plaza + 0.02, mat_idx=7)
    for s_i in range(8):
        add_uv_box(bm_br, u_min - 1.35 + s_i * 0.18, -59.2 + s_i * 0.32, 2.60 - s_i * 0.18, 0.34,
                   z_plaza - 0.08 + s_i * 0.02, z_plaza + 0.15 + s_i * 0.16, mat_idx=8)
    _add_steel_railing_uv(bm_br, u_min - 2.50, u_min - 0.10, -59.2, -56.8, z_plaza + 0.19, height=0.95, n_bars=2, n_posts=4, mat_idx=4)

    br_v = -74.6
    br_w = 5.60
    br_span = 7.05
    z_br1 = 6.55
    z_br2 = 10.35
    z_br_roof = 13.75
    for col_sv in (br_v - 2.1, br_v + 2.1):
        add_cylinder_uv(bm_br, alley_u + 1.5, col_sv, 0.32, z_alley - 0.04, z_br1 - 0.25, segs=12, mat_idx=0)
    add_uv_box(bm_br, alley_u, br_v, br_span, br_w, z_br1 - 0.32, z_br1 + 0.04, mat_idx=0)
    add_uv_box(bm_br, alley_u, br_v, br_span, br_w, z_br2 - 0.32, z_br2 + 0.04, mat_idx=0)

    for sgn_b in (-1.0, 1.0):
        sv_b = br_v + sgn_b * (0.5 * br_w - 0.18)
        add_uv_box(bm_br, alley_u, sv_b, br_span - 0.14, 0.26, z_br1, z_br1 + 0.72, mat_idx=0)
        _add_steel_railing_uv(bm_br, alley_u - 3.3, alley_u + 3.3, sv_b, sv_b, z_br1 + 0.72, height=0.38, n_bars=2, n_posts=5, mat_idx=4)
        for cu_col in (alley_u - 2.6, alley_u, alley_u + 2.6):
            add_uv_box(bm_br, cu_col, sv_b, 0.38, 0.38, z_br1 - 0.02, z_br_roof - 0.12, mat_idx=0)
        add_uv_box(bm_br, alley_u, sv_b, br_span - 0.14, 0.26, z_br2, z_br2 + 0.72, mat_idx=0)
        _add_steel_railing_uv(bm_br, alley_u - 3.3, alley_u + 3.3, sv_b, sv_b, z_br2 + 0.72, height=0.38, n_bars=2, n_posts=5, mat_idx=4)

    # Open slatted white pergola canopy on B-C bridge roof (walk_6p8/f_024 & 6p8_c_15!)
    add_uv_box(bm_br, alley_u, br_v, br_span + 0.15, br_w + 0.15, z_br_roof - 0.22, z_br_roof, mat_idx=0)
    _add_sloped_solid_canopy(
        bm_br, alley_u - 0.5 * br_span - 0.15, alley_u + 0.5 * br_span + 0.15,
        v_back=br_v - 0.5 * br_w - 0.20, v_front=br_v + 0.5 * br_w + 0.20,
        z_back=z_br_roof + 0.06, z_front=z_br_roof + 0.42,
        thick=0.05, n_bays=4, mat_canopy=3, mat_steel=4,
        include_front_posts=False, include_rafters=True, open_louvers=8,
    )

    obj_br = _compact_finalize(
        bm_br, "Block_C_BC_Bridge", col_ext, mat_list,
        confidence="Measured",
        sources=["VID-02 (l93_003)", "VID-03 (tour_wk/f_022, wk_06)", "VID-09 (6p8_west_04)"],
        notes="Open-sided 2-level B-C covered connector bridge, alley retaining wall, and NW marble steps."
    )

    return [obj_shell, obj_tc, obj_rf, obj_br]
