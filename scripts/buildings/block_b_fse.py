"""Phase 4 architecturally faithful modular builder for Block B (FAST School of Engineering).

Constructs Block B into editable parented child objects:
- Block_B_FSE: Plinth, L+chamfer structural cores, 45-degree central portal, asymmetric 4-bay
  North & East segmental-arch verandas (L1 jali, L2 mashrabiya), end bays, L1+L2 glass corner
  wraps, outer W/S/E/N facades, continuous cornice + stepped stone corbels.
- Block_B_Stair_North: Open helical spiral stair portico on North wing with cantilevered
  smooth-soffit helical concrete flights, open center void, G/L1/L2 landings, turquoise dentil frieze.
- Block_B_Stair_East: Open helical spiral stair portico on East wing (mirror-symmetric).
- Block_B_Dome: Central 12-sided turquoise-painted windowed drum + diamond-lozenge cupola & spire,
  plus 3 corner turquoise domelets (North-NE, East-NE, SE).
- Block_B_Roof_Structures: Elevated steel portal solar PV canopies (~2.0 m above roof deck),
  SW octagonal roof pavilion, green mechanical shelter, 5 blue water tanks, perimeter AC units.
"""

import math
import bmesh
from mathutils import Vector

from core.gis_loader import terrain_z, uv_to_xy
from core.arch_primitives import (
    uv_point_3d,
    _local_uv_pt,
    _sweep_quad_ribbon,
    add_uv_box,
    add_local_box,
    add_cylinder_uv,
    add_prism_uv,
    add_recessed_window_wall,
    add_corbel_brackets,
    add_turquoise_dome,
    add_helical_stair_ribbon,
    add_segmental_arch_veranda_bay,
    add_block_b_dome,
    add_elevated_solar_canopy,
    finalize_bmesh_object,
)


BLOCK_B_MAT_KEYS = [
    "sandstone",       # 0
    "peach_brick",     # 1
    "turquoise_tile",  # 2
    "glass_green",     # 3
    "frame_dark",      # 4
    "solar_pv",        # 5
    "steel",           # 6
    "turf_green",      # 7
    "plaque_white",    # 8
    "roof_grey",       # 9
    "water_tank_blue", # 10
    "wood_warm",       # 11
]


def _parent_child(child_obj, parent_obj):
    """Parent child_obj to parent_obj while preserving world transform."""
    child_obj.parent = parent_obj
    child_obj.matrix_parent_inverse = parent_obj.matrix_world.inverted()


def _add_chamfer_portal(bm, cfg, z_g0, g_h, l1_h, l2_h, cornice_h):
    """Build Block B's 45-degree chamfer entrance pavilion, red-brick portal, turquoise Moorish arch,
    L1/L2 jali slits, L2 mashrabiya clerestory, and stepped marble steps.
    """
    bay = cfg["courtyard_geometry"]
    ou, ov = bay["chamfer_portal_center_uv"]
    theta = math.radians(-135.0 + 90.0)  # -45 deg -> +lv faces (+0.707, +0.707) into courtyard
    ch_w = float(bay["chamfer_width_m"])
    portal_w = float(bay["portal_brick_width_m"])
    open_w = float(bay["portal_opening_width_m"])
    depth_v = float(bay["veranda_recess_depth_m"])

    z_g1 = z_g0 + g_h
    z_l1 = z_g1 + l1_h
    z_l2 = z_l1 + l2_h
    z_parapet_top = z_l2 + cornice_h

    # Flanking solid sandstone corner buttress blocks connecting chamfer to North/East verandas
    flank_w = 0.5 * (ch_w - portal_w)
    for sgn in (-1.0, 1.0):
        bx = sgn * (0.5 * portal_w + 0.5 * flank_w)
        add_local_box(bm, ou, ov, theta, bx, -0.35, z_g0 - 0.01, z_parapet_top, flank_w + 0.02, 1.40, mat_idx=0)
        add_local_box(bm, ou, ov, theta, bx, -0.22, z_parapet_top - 0.24, z_parapet_top + 0.06, flank_w + 0.02, 1.66, mat_idx=0)
        add_local_box(bm, ou, ov, theta, bx, 0.38, z_l2 + 0.36, z_l2 + 0.60, flank_w, 0.14, mat_idx=2)
        # Tall vertical corner pilaster rib & turquoise accent bands
        add_local_box(bm, ou, ov, theta, sgn * (0.5 * portal_w + 0.14), 0.36, z_g0 - 0.02, z_l2, 0.34, 0.24, mat_idx=0)
        add_local_box(bm, ou, ov, theta, bx, 0.36, z_g0 + 1.85, z_g0 + 2.05, flank_w, 0.12, mat_idx=2)
        add_local_box(bm, ou, ov, theta, bx, 0.36, z_g1 + 2.05, z_g1 + 2.25, flank_w, 0.12, mat_idx=2)

    # Back wall behind recessed chamfer foyer (non-overlapping with structural cores)
    add_local_box(bm, ou, ov, theta, 0.0, -depth_v - 0.35, z_g0 - 0.02, z_l2 - 0.02, ch_w - 0.40, 0.70, mat_idx=0)

    # Central brick/sandstone proud portal mass (cheek piers + spandrels around 3.7m opening)
    cheek_w = 0.5 * (portal_w - open_w)
    portal_front_y = 0.92
    portal_back_y = -1.25
    portal_depth = portal_front_y - portal_back_y
    portal_mid_y = 0.5 * (portal_front_y + portal_back_y)

    for sgn in (-1.0, 1.0):
        cx = sgn * (0.5 * open_w + 0.5 * cheek_w)
        # Cheek pier structural brick block + sandstone base plinth
        add_local_box(bm, ou, ov, theta, cx, portal_mid_y, z_g0 - 0.015, z_g0 + 0.50, cheek_w, portal_depth + 0.06, mat_idx=0)
        add_local_box(bm, ou, ov, theta, cx, portal_mid_y, z_g0 + 0.50, z_l2 - 0.02, cheek_w, portal_depth, mat_idx=1)
        # Tall vertical stepped sandstone pilaster framing center opening
        add_local_box(bm, ou, ov, theta, sgn * (0.5 * open_w + 0.20), portal_front_y + 0.06, z_g0 - 0.02, z_l2 - 0.02, 0.40, 0.18, mat_idx=0)
        # Paired vertical arched jali slit panels in brick cheek piers (G + L1)
        for jx_off in (-0.48, 0.48):
            jx = cx + jx_off
            add_local_box(bm, ou, ov, theta, jx, portal_front_y - 0.04, z_g0 + 1.05, z_g1 - 0.75, 0.58, 0.16, mat_idx=4)
            add_local_box(bm, ou, ov, theta, jx, portal_front_y + 0.02, z_g0 + 0.98, z_g0 + 1.08, 0.68, 0.18, mat_idx=0)
            add_local_box(bm, ou, ov, theta, jx, portal_front_y - 0.04, z_g1 + 0.75, z_l1 - 0.65, 0.58, 0.16, mat_idx=4)
            add_local_box(bm, ou, ov, theta, jx, portal_front_y + 0.02, z_g1 + 0.68, z_g1 + 0.78, 0.68, 0.18, mat_idx=0)
        # L2 cheek horizontal mashrabiya lattice window
        add_local_box(bm, ou, ov, theta, cx, portal_front_y - 0.04, z_l1 + 0.85, z_l2 - 0.65, cheek_w * 0.68, 0.14, mat_idx=4)
        add_local_box(bm, ou, ov, theta, cx, portal_front_y + 0.06, z_l1 + 0.75, z_l1 + 0.85, cheek_w * 0.74, 0.20, mat_idx=0)

    # Central recessed entrance foyer: marble double doors + dark bronze surround + steps
    add_local_box(bm, ou, ov, theta, 0.0, -depth_v + 0.18, z_g0, z_g0 + 3.25, open_w - 0.16, 0.24, mat_idx=3)
    add_local_box(bm, ou, ov, theta, 0.0, -depth_v + 0.28, z_g0, z_g0 + 3.32, 0.16, 0.18, mat_idx=4)
    add_local_box(bm, ou, ov, theta, 0.0, -depth_v + 0.28, z_g0 + 2.35, z_g0 + 2.48, open_w - 0.16, 0.18, mat_idx=4)
    for sgn in (-1.0, 1.0):
        add_local_box(bm, ou, ov, theta, sgn * 0.90, -depth_v + 0.26, z_g0 + 0.05, z_g0 + 2.32, 0.88, 0.10, mat_idx=11)

    # Recessed Smooth Four-Centered Pointed Turquoise Arch Surround (spanning G+L1 entry portal)
    z_arch_spring = z_g0 + g_h + 0.55
    z_arch_crown = z_l1 - 0.55
    z_spandrel_top = z_l1 - 0.04
    n_arch = 16
    half_ow = 0.5 * open_w
    rise = z_arch_crown - z_arch_spring
    hy = 0.5 * portal_depth - 0.04
    curve_arch = []
    for k in range(n_arch + 1):
        tk = -1.0 + 2.0 * (k / float(n_arch))
        xk = tk * half_ow
        zk = z_arch_spring + rise * max(0.0, 1.0 - (abs(tk) ** 1.45))
        curve_arch.append((xk, zk))
    # Smooth extruded arch spandrel front + back (zero chunky boxes!)
    pts_f = [_local_uv_pt(ou, ov, theta, -half_ow, portal_mid_y + hy, z_spandrel_top),
             _local_uv_pt(ou, ov, theta, +half_ow, portal_mid_y + hy, z_spandrel_top)] + [
        _local_uv_pt(ou, ov, theta, xk, portal_mid_y + hy, zk) for xk, zk in reversed(curve_arch)
    ]
    pts_b = [_local_uv_pt(ou, ov, theta, -half_ow, portal_mid_y - hy, z_spandrel_top),
             _local_uv_pt(ou, ov, theta, +half_ow, portal_mid_y - hy, z_spandrel_top)] + [
        _local_uv_pt(ou, ov, theta, xk, portal_mid_y - hy, zk) for xk, zk in reversed(curve_arch)
    ]
    vf = [bm.verts.new(p) for p in pts_f]
    vb = [bm.verts.new(p) for p in pts_b]
    bm.faces.new(vf).material_index = 1
    bm.faces.new(list(reversed(vb))).material_index = 1
    mn = len(vf)
    for k in range(mn):
        kn = (k + 1) % mn
        bm.faces.new([vf[kn], vf[k], vb[k], vb[kn]]).material_index = 1
    # Smooth turquoise-tiled curved arch ring proud of portal cheek
    ring_secs = []
    for xk, zk in curve_arch:
        ring_secs.append([
            _local_uv_pt(ou, ov, theta, xk, portal_front_y - 0.02, zk - 0.03),
            _local_uv_pt(ou, ov, theta, xk, portal_front_y + 0.10, zk - 0.03),
            _local_uv_pt(ou, ov, theta, xk, portal_front_y + 0.10, zk + 0.22),
            _local_uv_pt(ou, ov, theta, xk, portal_front_y - 0.02, zk + 0.22),
        ])
    _sweep_quad_ribbon(bm, ring_secs, mat_idx=2)
    # Recessed dark glazed arch tympanum behind turquoise arch
    add_local_box(bm, ou, ov, theta, 0.0, portal_back_y + 0.35, z_arch_spring - 0.15, z_arch_crown - 0.08, open_w - 0.20, 0.14, mat_idx=3)

    # L2 Central Portal Mashrabiya Arcade + Turquoise Frieze + Brick Portal Crown ending cleanly below clerestory
    add_local_box(bm, ou, ov, theta, 0.0, portal_mid_y, z_l1, z_l1 + 0.72, open_w + 0.02, portal_depth, mat_idx=1)
    add_local_box(bm, ou, ov, theta, 0.0, portal_front_y + 0.04, z_l1 + 0.18, z_l1 + 0.58, portal_w - 0.04, 0.10, mat_idx=2)
    add_local_box(bm, ou, ov, theta, 0.0, portal_mid_y, z_l2 - 0.78, z_l2 - 0.18, open_w + 0.02, portal_depth, mat_idx=1)
    add_local_box(bm, ou, ov, theta, 0.0, portal_back_y + 0.35, z_l1 + 0.72, z_l2 - 0.78, open_w, 0.12, mat_idx=3)
    for m_i in range(5):
        mx = -0.5 * open_w + (m_i / 4.0) * open_w
        add_local_box(bm, ou, ov, theta, mx, portal_front_y - 0.05, z_l1 + 0.72, z_l2 - 0.78, 0.08, 0.24, mat_idx=4)

    # Trim flanking brick portal cheeks cleanly at z_l2 - 0.18 + Stone Sill beneath Continuous 7-Pane Clerestory Ribbon
    add_local_box(bm, ou, ov, theta, 0.0, portal_mid_y, z_l2 - 0.18, z_l2 + 0.02, portal_w + 0.28, portal_depth + 0.24, mat_idx=0)
    # Continuous overhanging chamfer cornice aligned flush with North & East wing cornices (z_parapet_top)
    add_local_box(bm, ou, ov, theta, 0.0, 0.18, z_parapet_top - 0.28, z_parapet_top + 0.06, ch_w - 2.0 * flank_w + 0.20, 1.35, mat_idx=0)
    # Dark 7-pane recessed clerestory window ribbon tucked right beneath chamfer cornice (1cm inset top/bot vs mullions)
    cler_w = portal_w + 0.60
    add_local_box(bm, ou, ov, theta, 0.0, -0.05, z_l2 + 0.03, z_parapet_top - 0.29, cler_w, 0.14, mat_idx=3)
    for c_i in range(8):
        cm_x = -0.5 * cler_w + (c_i / 7.0) * cler_w
        add_local_box(bm, ou, ov, theta, cm_x, 0.02, z_l2 + 0.02, z_parapet_top - 0.28, 0.09, 0.18, mat_idx=4)
    for sgn in (-1.0, 1.0):
        # Slender cylindrical corner stone shafts flanking brick portal from ground up to cornice + tiny finial boss
        fx = sgn * (0.5 * portal_w + 0.26)
        fu = ou + fx * math.cos(theta) - 0.36 * math.sin(theta)
        fv = ov + fx * math.sin(theta) + 0.36 * math.cos(theta)
        add_cylinder_uv(bm, fu, fv, 0.28, z_g0 - 0.03, z_parapet_top - 0.28, segs=12, mat_idx=0)
        add_cylinder_uv(bm, fu, fv, 0.36, z_parapet_top - 0.32, z_parapet_top - 0.08, segs=12, mat_idx=2)


def _add_wing_veranda(bm, ou, ov, theta, bay_widths, depth_v, z_g0, g_h, l1_h, l2_h, col_pos_after_idx=2):
    """Build asymmetric 4-bay segmental arch veranda wing with intermediate tall cylindrical column."""
    total_w = sum(bay_widths)
    cur_x = -0.5 * total_w
    z_l2 = z_g0 + g_h + l1_h + l2_h
    c, s = math.cos(theta), math.sin(theta)
    for idx, bw in enumerate(bay_widths):
        bx = cur_x + 0.5 * bw
        add_segmental_arch_veranda_bay(
            bm, ou, ov, theta, bx, bw, depth_v,
            z_g0, g_h, l1_h, l2_h,
            is_wide_center=(abs(bw - max(bay_widths)) < 0.25 and bw >= 5.0),
            mat_wall=0, mat_brick=1, mat_teal=2, mat_glass=3, mat_frame=4,
            add_left_pier=(idx == 0), seg_steps=8,
        )
        if idx == col_pos_after_idx:
            # Engaged circular stone column dividing the 3-bay triplet from the 4.3m stair-adjacent bay
            px = cur_x + bw
            col_u = ou + px * c - 0.18 * s
            col_v = ov + px * s + 0.18 * c
            add_cylinder_uv(bm, col_u, col_v, 0.34, z_g0 - 0.05, z_l2 - 0.03, segs=12, mat_idx=0)
            add_cylinder_uv(bm, col_u, col_v, 0.42, z_g0 - 0.03, z_g0 + 0.45, segs=12, mat_idx=0)
            add_cylinder_uv(bm, col_u, col_v, 0.42, z_l2 - 0.30, z_l2 - 0.01, segs=12, mat_idx=2)
        cur_x += bw


def _add_enclosed_end_bay(bm, ou, ov, theta, bay_w, num_wins, z_g0, g_h, l1_h, l2_h):
    """Build enclosed solid sandstone wall bay past each spiral stair (verified in fse-photo-2 & omh_010)."""
    z_g1 = z_g0 + g_h
    z_l1 = z_g1 + l1_h
    z_l2 = z_l1 + l2_h
    wall_t = 0.68
    add_local_box(bm, ou, ov, theta, 0.0, 0.0, z_g0 - 0.01, z_l2 - 0.03, bay_w - 0.02, wall_t, mat_idx=0)
    # Horizontal turquoise tile divider bands at G & L1 mid-pier + continuous L2 sill ledge
    add_local_box(bm, ou, ov, theta, 0.0, 0.04, z_g0 + 1.85, z_g0 + 2.02, bay_w - 0.04, wall_t + 0.04, mat_idx=2)
    add_local_box(bm, ou, ov, theta, 0.0, 0.04, z_g1 + 2.05, z_g1 + 2.22, bay_w - 0.04, wall_t + 0.04, mat_idx=2)
    add_local_box(bm, ou, ov, theta, 0.0, 0.40, z_l1 - 0.14, z_l1 + 0.04, bay_w - 0.02, 0.16, mat_idx=0)
    win_step = bay_w / float(num_wins)
    win_w = min(2.20, win_step * 0.56)
    for w_i in range(num_wins):
        wx = -0.5 * bay_w + (w_i + 0.5) * win_step
        for z_fl, fl_h in ((z_g0, g_h), (z_g1, l1_h), (z_l1, l2_h)):
            wz0 = z_fl + 0.85
            wz1 = z_fl + fl_h - 0.72
            add_local_box(bm, ou, ov, theta, wx, 0.5 * wall_t + 0.02, wz0, wz1, win_w, 0.10, mat_idx=3)
            add_local_box(bm, ou, ov, theta, wx, 0.5 * wall_t + 0.06, wz0 - 0.08, wz0 + 0.02, win_w + 0.16, 0.16, mat_idx=0)
            add_local_box(bm, ou, ov, theta, wx, 0.5 * wall_t + 0.06, wz1 - 0.02, wz1 + 0.08, win_w + 0.14, 0.14, mat_idx=4)


def _add_corner_wrap(bm, cu, cv, corner_type, wrap_w, z_g0, g_h, l1_h, l2_h):
    """Build 3.1m x 3.1m L1+L2 continuous dark-glass corner wrap with flanking columns + brick ground base.

    corner_type in {"NE_NORTH", "NE_EAST", "SE", "SW", "NW"} specifies outer corner vertex (cu, cv).
    """
    z_g1 = z_g0 + g_h
    z_l1 = z_g1 + l1_h
    z_l2 = z_l1 + l2_h
    sx_dir = -1.0 if corner_type in ("NE_NORTH", "NE_EAST", "SE") else 1.0
    sy_dir = -1.0 if corner_type in ("NE_NORTH", "NE_EAST", "NW") else 1.0
    mid_u = cu + sx_dir * 0.5 * wrap_w
    mid_v = cv + sy_dir * 0.5 * wrap_w
    glass_w = wrap_w - 0.36

    # Ground floor solid sandstone/brick corner room + proud recessed dark window slits
    add_uv_box(bm, mid_u, mid_v, wrap_w, wrap_w, z_g0 - 0.02, z_g1 - 0.25, mat_idx=0)
    add_uv_box(bm, cu + sx_dir * 0.5 * wrap_w, cv - sy_dir * 0.02, 1.35, 0.10, z_g0 + 0.90, z_g1 - 0.70, mat_idx=3)
    add_uv_box(bm, cu - sx_dir * 0.02, cv + sy_dir * 0.5 * wrap_w, 0.10, 1.35, z_g0 + 0.90, z_g1 - 0.70, mat_idx=3)

    # Structural floor slabs at L1 and L2 + L2 roof slab (clear of poly_roof & outer walls)
    add_uv_box(bm, mid_u, mid_v, wrap_w, wrap_w, z_g1 - 0.24, z_g1 + 0.04, mat_idx=0)
    add_uv_box(bm, mid_u, mid_v, wrap_w, wrap_w, z_l1 - 0.24, z_l1 + 0.04, mat_idx=0)
    add_uv_box(bm, mid_u, mid_v, wrap_w, wrap_w, z_l2 - 0.28, z_l2 - 0.03, mat_idx=0)
    add_uv_box(bm, mid_u + sx_dir * 0.55, mid_v + sy_dir * 0.55, wrap_w - 1.15, wrap_w - 1.15, z_g1 + 0.06, z_l2 - 0.30, mat_idx=0)

    # Continuous L1 + L2 dark tinted corner curtain glazing wrapped around corner (staggered Z -> 0 zfighting)
    add_uv_box(bm, mid_u - sx_dir * 0.12, mid_v - sy_dir * 0.12, glass_w, glass_w, z_g1 + 0.04, z_l1 - 0.24, mat_idx=3)
    add_uv_box(bm, mid_u - sx_dir * 0.12, mid_v - sy_dir * 0.12, glass_w, glass_w, z_l1 + 0.04, z_l2 - 0.28, mat_idx=3)
    add_uv_box(bm, mid_u, mid_v, wrap_w + 0.06, wrap_w + 0.06, z_l1 - 0.12, z_l1 + 0.08, mat_idx=2)
    add_uv_box(bm, cu + sx_dir * 0.08, cv + sy_dir * 0.08, 0.22, 0.22, z_g1 + 0.03, z_l2 - 0.05, mat_idx=4)
    for du, dv in ((sx_dir * wrap_w, 0.0), (0.0, sy_dir * wrap_w)):
        add_cylinder_uv(bm, cu + du - sx_dir * 0.16, cv + dv - sy_dir * 0.16, 0.30, z_g0 - 0.05, z_l2 - 0.04, segs=12, mat_idx=0)


def _build_spiral_stair_portico(name, ou, ov, theta, w_portico, proj, depth_v,
                                z_g0, g_h, l1_h, l2_h, cornice_h, parent_obj, col, mat_list,
                                mirror_helix=False):
    """Build one open helical spiral stair portico child object with cantilevered continuous flights."""
    bm = bmesh.new()
    z_g1 = z_g0 + g_h
    z_l1 = z_g1 + l1_h
    z_l2 = z_l1 + l2_h
    z_parapet_top = z_l2 + cornice_h

    pier_w = 0.92
    half_w = 0.5 * w_portico

    # Side corner piers projecting +proj proud of veranda line (with extended stone footings to prevent floating!)
    for sgn in (-1.0, 1.0):
        px = sgn * (half_w - 0.5 * pier_w)
        # Outer sandstone square pier at projecting courtyard corners (extended down -0.85m into apron plinth)
        add_local_box(bm, ou, ov, theta, px, proj - 0.5 * pier_w, z_g0 - 0.85, z_parapet_top, pier_w, pier_w, mat_idx=0)
        add_local_box(bm, ou, ov, theta, px, proj - 0.5 * pier_w, z_g0 - 0.88, z_g0 + 0.50, pier_w + 0.08, pier_w + 0.08, mat_idx=0)
        add_local_box(bm, ou, ov, theta, px, proj - 0.5 * pier_w, z_g0 + 1.85, z_g0 + 2.05, pier_w + 0.05, pier_w + 0.05, mat_idx=2)
        add_local_box(bm, ou, ov, theta, px, proj - 0.5 * pier_w, z_g1 + 2.05, z_g1 + 2.25, pier_w + 0.05, pier_w + 0.05, mat_idx=2)
        # Short brick/stone side return nibs tying front pier back to wing front line (leaving airy side windows)
        add_local_box(bm, ou, ov, theta, px, 0.5 * (proj - pier_w), z_g0, z_g0 + 1.05, 0.36, proj - pier_w, mat_idx=0)
        add_local_box(bm, ou, ov, theta, px, 0.5 * (proj - pier_w), z_g1 - 0.35, z_g1 + 1.05, 0.36, proj - pier_w, mat_idx=1)
        add_local_box(bm, ou, ov, theta, px, 0.5 * (proj - pier_w), z_l1 - 0.35, z_l1 + 1.05, 0.36, proj - pier_w, mat_idx=1)
        # Rear pier tucked cleanly clear of Block_B_FSE veranda pier line (-0.08m inset -> 0 z-fighting!)
        add_local_box(bm, ou, ov, theta, px, -0.40, z_g0 + 0.03, z_l2 - 0.08, pier_w, 0.56, mat_idx=0)

    # Thin clean top fascia header beam leaving full-height portico void open up to z_l2 - 0.24
    add_local_box(bm, ou, ov, theta, 0.0, proj - 0.34, z_l2 - 0.26, z_l2, w_portico - 2 * pier_w, 0.56, mat_idx=0)
    # Overhanging roof deck slab & deep parapet cornice (inset 3cm inside outer piers & clear of Block_B_FSE roof!)
    add_local_box(bm, ou, ov, theta, 0.0, 0.5 * proj + 0.02, z_l2, z_l2 + 0.24, w_portico - 0.06, proj - 0.04, mat_idx=9)
    # Front and side parapet/cornice wraps (side parapets stop clear of front parapet 0.44m!)
    add_local_box(bm, ou, ov, theta, 0.0, proj - 0.22, z_l2 + 0.24, z_parapet_top + 0.08, w_portico + 0.12, 0.44, mat_idx=0)
    for sgn in (-1.0, 1.0):
        add_local_box(bm, ou, ov, theta, sgn * (half_w - 0.16), 0.5 * (proj - 0.46) + 0.02, z_l2 + 0.24, z_parapet_top + 0.08, 0.40, proj - 0.48, mat_idx=0)
    # Projecting upper fascia overhang & turquoise dentil frieze strip beneath cornice
    add_local_box(bm, ou, ov, theta, 0.0, proj + 0.08, z_parapet_top - 0.18, z_parapet_top + 0.14, w_portico + 0.56, 0.34, mat_idx=0)
    for sgn in (-1.0, 1.0):
        add_local_box(bm, ou, ov, theta, sgn * (half_w + 0.05), 0.5 * (proj - 0.12), z_parapet_top - 0.18, z_parapet_top + 0.14, 0.36, proj - 0.14, mat_idx=0)
    add_local_box(bm, ou, ov, theta, 0.0, proj + 0.06, z_l2 + 0.15, z_l2 + 0.50, w_portico + 0.20, 0.16, mat_idx=2)
    n_dentils = 13
    for d_i in range(n_dentils):
        dx = -half_w + 0.35 + (w_portico - 0.70) * (d_i / float(n_dentils - 1))
        add_local_box(bm, ou, ov, theta, dx, proj + 0.16, z_l2 + 0.50, z_l2 + 0.70, 0.22, 0.12, mat_idx=8)

    # Interior floor landings (G plinth slab ends 5cm higher than pier footing z_g0-0.85 -> 0 zfighting!)
    add_local_box(bm, ou, ov, theta, 0.0, 0.5 * (proj - depth_v), z_g0 - 0.80, z_g0 + 0.01, w_portico - 0.12, proj + depth_v - 0.08, mat_idx=9)
    add_local_box(bm, ou, ov, theta, 0.0, -0.5 * depth_v - 0.12, z_g1 - 0.24, z_g1 + 0.02, w_portico - 0.24, depth_v - 0.10, mat_idx=0)
    add_local_box(bm, ou, ov, theta, 0.0, -0.5 * depth_v - 0.12, z_l1 - 0.24, z_l1 + 0.02, w_portico - 0.24, depth_v - 0.10, mat_idx=0)

    # Cantilevered Smooth-Soffit Helical Stair Flights (G -> L1 and L1 -> L2) with mirror symmetry between wings!
    c, s = math.cos(theta), math.sin(theta)
    helix_lv = 0.55
    helix_u = ou - helix_lv * s
    helix_v = ov + helix_lv * c
    r_in, r_out = 0.92, 2.58
    if mirror_helix:
        ang_start = +1.68 * math.pi
        ang_end = -0.22 * math.pi  # sweeps CW across courtyard front (+pi/2) symmetrically to East stair
    else:
        ang_start = -0.68 * math.pi
        ang_end = +1.22 * math.pi  # sweeps CCW across courtyard front (+pi/2)

    # Flight 1 (G -> L1)
    add_helical_stair_ribbon(
        bm, helix_u, helix_v, theta, z_g0 + 0.02, z_g1 + 0.02,
        r_in, r_out, ang_start, ang_end, steps=22, slab_t=0.34,
        mat_conc=0, mat_tread=8, mat_rail=4,
    )
    # Flight 2 (L1 -> L2)
    add_helical_stair_ribbon(
        bm, helix_u, helix_v, theta, z_g1 + 0.02, z_l1 + 0.02,
        r_in, r_out, ang_start, ang_end, steps=22, slab_t=0.34,
        mat_conc=0, mat_tread=8, mat_rail=4,
    )
    # Landing-end guardrails on L1 & L2 facing open spiral void
    add_local_box(bm, ou, ov, theta, 0.0, -0.35, z_g1 + 0.02, z_g1 + 1.00, 1.85, 0.06, mat_idx=4)
    add_local_box(bm, ou, ov, theta, 0.0, -0.35, z_l1 + 0.02, z_l1 + 1.00, 1.85, 0.06, mat_idx=4)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = finalize_bmesh_object(
        bm, name, col, mat_list,
        confidence="Measured",
        sources=["IMG-FSE-02", "VID-02 (tour_px1/f_005)", "VID-04 (walk_6p8/f_009)", "VID-05 (promo_3am/f_010)"],
        notes="Cantilevered smooth-soffit open helical stair portico with turquoise dentil cornice",
    )
    _parent_child(obj, parent_obj)
    return obj


def _build_roof_structures(cfg, z_roof, z_parapet_top, parent_obj, col, mat_list):
    """Build Block_B_Dome (main dome + 3 corner domelets) and Block_B_Roof_Structures."""
    dome_cfg = cfg["dome"]

    # 1. Block_B_Dome (Central 12-sided turquoise drum + diamond cupola on podium + 4 corner domelets)
    bm_dome = bmesh.new()
    add_block_b_dome(
        bm_dome,
        dome_cfg["center_u"], dome_cfg["center_v"], z_roof + 0.02,
        radius=dome_cfg["radius_m"],
        podium_h=dome_cfg.get("podium_h_m", 1.45),
        drum_h=dome_cfg["drum_h_m"],
        cap_h=dome_cfg["cap_h_m"],
        mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=8,
    )
    # 4 Turquoise corner domelets verified on North-NE, East-NE, SE, and SW corners
    bounds = cfg["outer_bounds_uv"]
    wrap_w = float(cfg["courtyard_geometry"]["corner_wrap_width_m"])
    half_w = 0.5 * wrap_w
    for dcu, dcv in (
        (cfg["courtyard_geometry"]["u_wing_front"] - half_w, bounds["north_v_max"] - half_w),  # North wing NE tip
        (bounds["east_u_max"] - half_w, cfg["courtyard_geometry"]["v_wing_front"] - half_w),  # East wing NE tip
        (bounds["east_u_max"] - half_w, bounds["south_v_min"] + half_w),                      # SE corner
        (bounds["west_u_min"] + half_w, bounds["south_v_min"] + half_w),                      # SW corner (solar_008)
    ):
        add_block_b_dome(
            bm_dome, dcu, dcv, z_roof + 0.02,
            radius=1.05, podium_h=0.22, drum_h=0.92, cap_h=1.18,
            mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=8,
        )
    bmesh.ops.recalc_face_normals(bm_dome, faces=bm_dome.faces)
    dome_obj = finalize_bmesh_object(
        bm_dome, "Block_B_Dome", col, mat_list,
        confidence="Measured",
        sources=["IMG-FSE-02", "VID-02 (tour_px1/f_005)", "VID-09 (drone_l93/f_012)", "6p8_west_04", "solar_bq/f_008"],
        notes="Raised clerestory podium + 12-sided turquoise windowed drum + diamond cupola + 4 corner domelets",
    )
    _parent_child(dome_obj, parent_obj)

    # 2. Block_B_Roof_Structures (Elevated solar PV canopies, SW octagonal pavilion, shelter, tanks, ACs)
    bm_roof = bmesh.new()

    # Refined elevated steel portal-frame solar canopies matching aerials (solar_008 & west_04)
    add_elevated_solar_canopy(
        bm_roof, -147.6, -127.0, -62.5, -25.0, z_roof,
        canopy_h=1.70, row_spacing=2.85, panel_depth=2.05, tilt_deg=20,
        mat_pv=5, mat_steel=6, along_u=True,
    )
    add_elevated_solar_canopy(
        bm_roof, -121.5, -81.2, -85.0, -70.0, z_roof,
        canopy_h=1.70, row_spacing=2.65, panel_depth=2.05, tilt_deg=20,
        mat_pv=5, mat_steel=6, along_u=True,
    )

    # SW Octagonal Open Roof Pavilion (-136.5, -75.0, r=2.45m) seen in solar_bq/f_008 & 6p8_west_04
    pav_u, pav_v, pav_r = -136.5, -75.0, 2.45
    add_cylinder_uv(bm_roof, pav_u, pav_v, pav_r + 0.30, z_roof - 0.04, z_roof + 0.22, segs=8, mat_idx=0)
    for k in range(8):
        th = (k + 0.5) * (2.0 * math.pi / 8.0)
        pu = pav_u + (pav_r - 0.18) * math.cos(th)
        pv = pav_v + (pav_r - 0.18) * math.sin(th)
        add_cylinder_uv(bm_roof, pu, pv, 0.16, z_roof + 0.20, z_roof + 2.68, segs=8, mat_idx=0)
    add_cylinder_uv(bm_roof, pav_u, pav_v, pav_r + 0.20, z_roof + 2.65, z_roof + 3.05, segs=8, mat_idx=2)
    # Conical octagonal cap embedded (-0.06m) cleanly into top collar (0 floating parts in QA!)
    p_apex = bm_roof.verts.new(uv_point_3d(pav_u, pav_v, z_roof + 4.10))
    pav_ring = []
    for k in range(8):
        th = (k + 0.5) * (2.0 * math.pi / 8.0)
        pav_ring.append(bm_roof.verts.new(uv_point_3d(pav_u + (pav_r + 0.22) * math.cos(th),
                                                      pav_v + (pav_r + 0.22) * math.sin(th), z_roof + 2.98)))
    for k in range(8):
        kn = (k + 1) % 8
        bm_roof.faces.new([pav_ring[k], pav_ring[kn], p_apex]).material_index = 2
    bm_roof.faces.new(list(reversed(pav_ring))).material_index = 0

    # Green equipment / mechanical shelter behind Dome (drone_l93/f_012, clear of pavilion plinth)
    add_uv_box(bm_roof, -131.2, -72.8, 4.4, 3.6, z_roof - 0.03, z_roof + 2.25, mat_idx=7)
    add_uv_box(bm_roof, -131.2, -72.8, 4.7, 3.9, z_roof + 2.25, z_roof + 2.42, mat_idx=9)

    # 5 Blue cylindrical rooftop water tanks on steel cradle frames (solar_bq & drone_l93)
    for t_i in range(5):
        tu = -139.2 + t_i * 1.85
        tv = -83.4
        add_uv_box(bm_roof, tu, tv, 1.35, 1.35, z_roof - 0.04, z_roof + 0.35, mat_idx=6)
        add_cylinder_uv(bm_roof, tu, tv, 0.62, z_roof + 0.34, z_roof + 1.72, segs=12, mat_idx=10)

    # Perimeter split AC condenser units along West & South parapet deck (anchored into roof slab)
    for v_ac in (-68.0, -64.0, -56.0, -52.0, -44.0, -40.0, -32.0, -28.0):
        add_uv_box(bm_roof, -148.1, v_ac, 0.45, 0.95, z_roof - 0.04, z_roof + 0.72, mat_idx=8)
    for u_ac in (-136.0, -130.0, -124.0, -112.0, -104.0, -96.0, -88.0):
        add_uv_box(bm_roof, u_ac, -85.8, 0.95, 0.45, z_roof - 0.04, z_roof + 0.72, mat_idx=8)

    bmesh.ops.recalc_face_normals(bm_roof, faces=bm_roof.faces)
    roof_obj = finalize_bmesh_object(
        bm_roof, "Block_B_Roof_Structures", col, mat_list,
        confidence="Measured",
        sources=["VID-09 (drone_l93/f_012)", "VID-11 (solar_bq/f_006..009)", "6p8_west_04"],
        notes="Elevated solar canopies, SW octagonal roof pavilion, green shelter, water tanks, AC condensers",
    )
    _parent_child(roof_obj, parent_obj)
    return dome_obj, roof_obj


def build_block_b(col, mats, terrain_plane, cfg):
    """Build Block_B_FSE and its modular child objects cleanly from campus_parameters.json."""
    mat_list = [mats[k] for k in BLOCK_B_MAT_KEYS]

    bounds = cfg["outer_bounds_uv"]
    bay = cfg["courtyard_geometry"]
    ht = cfg["heights_above_plinth_m"]

    u_min = float(bounds["west_u_min"])     # -149.4
    u_max = float(bounds["east_u_max"])     # -79.0
    v_min = float(bounds["south_v_min"])    # -87.0
    v_max = float(bounds["north_v_max"])    # -22.5
    u_wing = float(bay["u_wing_front"])     # -124.0
    v_wing = float(bay["v_wing_front"])     # -65.2
    d_ch = 9.80
    depth_v = float(bay["veranda_recess_depth_m"])  # 2.35
    wrap_w = float(bay["corner_wrap_width_m"])     # 3.10

    z_plinth = terrain_z(*uv_to_xy(-122.0, -56.0), terrain_plane) + float(cfg.get("plinth_offset_m", 0.58))
    z_g0 = z_plinth
    z_plinth_bot = z_g0 - 2.35
    g_h = float(ht["g_h"])                  # 3.95
    l1_h = float(ht["l1_h"])                # 3.80
    l2_h = float(ht["l2_h"])                # 3.70
    cornice_h = float(ht["cornice_h"])      # 1.15
    z_g1 = z_g0 + g_h
    z_l1 = z_g1 + l1_h
    z_l2 = z_l1 + l2_h
    z_roof = z_l2 + 0.24
    z_parapet_top = z_l2 + cornice_h

    bm = bmesh.new()

    # 1. Unified Non-Overlapping 7-Gon Foundation Plinth (top 3cm below z_g0 -> 0 shared z_g0 z-fighting!)
    poly_plinth = [
        (u_min - 0.12, v_min - 0.12),
        (u_max + 0.12, v_min - 0.12),
        (u_max + 0.12, v_wing + 0.12),
        (u_wing + d_ch + 0.08, v_wing + 0.12),
        (u_wing + 0.12, v_wing + d_ch + 0.08),
        (u_wing + 0.12, v_max + 0.12),
        (u_min - 0.12, v_max + 0.12),
    ]
    add_prism_uv(bm, poly_plinth, z_plinth_bot, z_g0 - 0.03, mat_idx=9)

    # 2. Inset Non-Overlapping Interior Structural Cores (clear z_g0+0.05..z_l2-0.05 & inset inside exterior walls!)
    add_uv_box(bm, 0.5 * (-148.68 + -127.08), 0.5 * (-86.28 + -23.22),
               148.68 - 127.08, 86.28 - 23.22,
               z_g0 + 0.05, z_l2 - 0.05, mat_idx=0)
    add_uv_box(bm, 0.5 * (-127.04 + -79.72), 0.5 * (-86.28 + -68.28),
               127.04 - 79.72, 86.28 - 68.28,
               z_g0 + 0.05, z_l2 - 0.05, mat_idx=0)
    poly_chamfer_core = [
        (-127.02, -68.22),
        (-114.60, -68.22),
        (-126.32, -56.50),
        (-127.02, -56.50),
    ]
    add_prism_uv(bm, poly_chamfer_core, z_g0 + 0.05, z_l2 - 0.05, mat_idx=0)

    # 3. Unified 7-Gon Main Roof Deck Slab (inset 3cm inside outer walls -> 0 coplanar edge z-fighting!)
    poly_roof = [
        (u_min + 0.03, v_min + 0.03),
        (u_max - 0.03, v_min + 0.03),
        (u_max - 0.03, v_wing - 0.03),
        (u_wing + d_ch - 0.03, v_wing - 0.03),
        (u_wing - 0.03, v_wing + d_ch - 0.03),
        (u_wing - 0.03, v_max - 0.03),
        (u_min + 0.03, v_max - 0.03),
    ]
    add_prism_uv(bm, poly_roof, z_l2 - 0.05, z_roof - 0.01, mat_idx=9)

    # 4. Courtyard 45-degree Chamfer Entrance Pavilion + 4-Step Chamfer Marble Landing
    _add_chamfer_portal(bm, cfg, z_g0, g_h, l1_h, l2_h, cornice_h)

    # 5. Asymmetric 4-Bay Verandas: North Wing (v in [-55.4, -37.8]) & East Wing (u in [-114.2, -96.6])
    bay_ws = list(bay["wing_bay_widths_m"])  # [3.95, 5.40, 3.95, 4.30]
    # North Wing: +lv faces +u (theta = -pi/2), +lu runs from v=-37.8 (lu=-8.8) to v=-55.4 (lu=+8.8)
    _add_wing_veranda(
        bm, u_wing, -46.6, -0.5 * math.pi, list(reversed(bay_ws)),
        depth_v, z_g0, g_h, l1_h, l2_h, col_pos_after_idx=0,
    )
    # East Wing: +lv faces +v (theta = 0.0), +lu runs from u=-114.2 (lu=-8.8) to u=-96.6 (lu=+8.8)
    _add_wing_veranda(
        bm, -105.4, v_wing, 0.0, bay_ws,
        depth_v, z_g0, g_h, l1_h, l2_h, col_pos_after_idx=2,
    )

    # 6. Enclosed Solid End Bays Past Dual Spiral Stair Porticos + 5 Glass Corner Wraps
    # North End Bay: 1 solid framed window bay (4.60m, v in [-30.2, -25.6]) + NE-North corner wrap (v in [-25.6, -22.5])
    _add_enclosed_end_bay(bm, u_wing - 0.34, -27.9, -0.5 * math.pi, 4.60, 1, z_g0, g_h, l1_h, l2_h)
    add_cylinder_uv(bm, u_wing - 0.18, -25.60, 0.32, z_g0 - 0.05, z_l2 - 0.04, segs=12, mat_idx=0)
    # East End Bays: 2 solid framed window bays (total 6.90m, u in [-89.0, -82.1]) + NE-East corner wrap
    _add_enclosed_end_bay(bm, -85.55, v_wing - 0.34, 0.0, 6.90, 2, z_g0, g_h, l1_h, l2_h)
    add_cylinder_uv(bm, -82.10, v_wing - 0.18, 0.32, z_g0 - 0.05, z_l2 - 0.04, segs=12, mat_idx=0)

    # 5 Corner Wraps (NE_NORTH, NE_EAST, SE, SW, NW)
    _add_corner_wrap(bm, u_wing, v_max, "NE_NORTH", wrap_w, z_g0, g_h, l1_h, l2_h)
    _add_corner_wrap(bm, u_max, v_wing, "NE_EAST", wrap_w, z_g0, g_h, l1_h, l2_h)
    _add_corner_wrap(bm, u_max, v_min, "SE", wrap_w, z_g0, g_h, l1_h, l2_h)
    _add_corner_wrap(bm, u_min, v_min, "SW", wrap_w, z_g0, g_h, l1_h, l2_h)
    _add_corner_wrap(bm, u_min, v_max, "NW", wrap_w, z_g0, g_h, l1_h, l2_h)

    # 7. Crisp Multi-Bay Outer Facades (W, S, E, N) - SINGLE BAY LENGTH = total_len / num_bays!
    wall_t = 0.68
    for z_fl, fl_h in ((z_g0, g_h), (z_g1, l1_h), (z_l1, l2_h)):
        win_h = fl_h - 1.50
        z_top_wall = (z_fl + fl_h - 0.03) if z_fl > z_l1 - 0.5 else (z_fl + fl_h)
        # West Outer Wall (-u): v in [-83.9, -25.6] = 58.3m -> 14 bays of 4.164m
        add_recessed_window_wall(
            bm, "-u", u_min + 0.5 * wall_t, -54.75, 58.30 / 14.0, wall_t,
            z_fl, z_top_wall, 14, 2.35, win_h, 0.85,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=(z_fl > z_g0 + 1.0), mat_teal=2,
        )
        # South Outer Wall (-v): u in [-146.3, -82.1] = 64.2m -> 15 bays of 4.280m
        add_recessed_window_wall(
            bm, "-v", -114.20, v_min + 0.5 * wall_t, 64.20 / 15.0, wall_t,
            z_fl, z_top_wall, 15, 2.40, win_h, 0.85,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=(z_fl > z_g0 + 1.0), mat_teal=2,
        )
        # East End Wall (+u): v in [-83.9, -68.3] = 15.6m -> 4 bays of 3.900m
        add_recessed_window_wall(
            bm, "+u", u_max - 0.5 * wall_t, -76.10, 15.60 / 4.0, wall_t,
            z_fl, z_top_wall, 4, 2.10, win_h, 0.85,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=(z_fl > z_g0 + 1.0), mat_teal=2,
        )
        # North End Wall (+v, facing Block A): u in [-146.3, -127.1] = 19.2m -> 5 bays of 3.840m
        add_recessed_window_wall(
            bm, "+v", -136.70, v_max - 0.5 * wall_t, 19.20 / 5.0, wall_t,
            z_fl, z_top_wall, 5, 2.15, win_h, 0.85,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=(z_fl > z_g0 + 1.0), mat_teal=2,
        )

    # Intermediate proud brick pilasters along outer W & S facades (skip corner seams i=0, i=N!)
    for i in range(1, 14):
        pv = -83.9 + (58.3 / 14.0) * i
        add_uv_box(bm, u_min - 0.06, pv, 0.10, 0.52, z_g0, z_l2 - 0.04, mat_idx=1)
    for i in range(1, 15):
        pu = -146.3 + (64.2 / 15.0) * i
        add_uv_box(bm, pu, v_min - 0.06, 0.52, 0.10, z_g0, z_l2 - 0.04, mat_idx=1)

    # 8. Continuous Non-Overlapping Parapet Walls, Turquoise Frieze, & Stepped Stone Corbels
    par_w = 0.44
    gap = 0.01  # keep 1cm corner separation so adjacent parapet caps never coplanar z-fight
    # Outer W, S, E, N parapets + projecting fascia caps (partitioned cleanly at corners)
    parapet_segs = [
        # South wall full run
        (0.5 * (u_min + u_max), v_min + 0.5 * par_w, u_max - u_min, par_w, "-v"),
        # North wall full run
        (0.5 * (u_min + u_wing), v_max - 0.5 * par_w, u_wing - u_min, par_w, "+v"),
        # West wall between South and North parapets
        (u_min + 0.5 * par_w, 0.5 * (v_min + v_max), par_w, (v_max - v_min) - 2.0 * (par_w + gap), "-u"),
        # East outer end wall between South parapet and East wing parapet
        (u_max - 0.5 * par_w, 0.5 * (v_min + v_wing), par_w, (v_wing - v_min) - 2.0 * (par_w + gap), "+u"),
        # Courtyard wing parapets (North veranda + North end bay; East veranda + East end bays)
        (u_wing - 0.5 * par_w, -46.6, par_w, 17.6, "+u"),
        (u_wing - 0.5 * par_w, -26.35 - 0.5 * par_w, par_w, 7.70 - (par_w + gap), "+u"),
        (-105.4, v_wing - 0.5 * par_w, 17.6, par_w, "+v"),
        (-84.0 - 0.5 * par_w, v_wing - 0.5 * par_w, 10.0 - (par_w + gap), par_w, "+v"),
    ]
    for cu_p, cv_p, su_p, sv_p, fdir in parapet_segs:
        add_uv_box(bm, cu_p, cv_p, su_p, sv_p, z_roof, z_parapet_top, mat_idx=0)
        # Proud overhanging top cornice & turquoise upper frieze (inset 4cm from inner parapet face -> 0 coplanar faces!)
        sx = 1.0 if fdir == "+u" else (-1.0 if fdir == "-u" else 0.0)
        sy = 1.0 if fdir == "+v" else (-1.0 if fdir == "-v" else 0.0)
        c_out, c_in = 0.18, 0.04
        add_uv_box(bm, cu_p + 0.5 * (c_out + c_in) * sx, cv_p + 0.5 * (c_out + c_in) * sy,
                   su_p + (c_out - c_in) * abs(sx), sv_p + (c_out - c_in) * abs(sy),
                   z_parapet_top - 0.24, z_parapet_top + 0.06, mat_idx=0)
        f_out, f_in = 0.06, 0.16
        add_uv_box(bm, cu_p + 0.5 * (f_out + f_in) * sx, cv_p + 0.5 * (f_out + f_in) * sy,
                   su_p + (f_out - f_in) * abs(sx), sv_p + (f_out - f_in) * abs(sy),
                   z_roof + 0.12, z_roof + 0.36, mat_idx=2)

    # Corbel brackets beneath cornice along W, S, and courtyard verandas (offset 2cm proud of wall face)
    add_corbel_brackets(bm, "-u", u_min, 0.0, [-80 + k * 4.0 for k in range(15)],
                        out_base=0.02, out_proj=0.22, z_top=z_parapet_top - 0.24, h_corbel=0.28, w_corbel=0.18, mat_idx=0)
    add_corbel_brackets(bm, "-v", 0.0, v_min, [-143 + k * 4.2 for k in range(15)],
                        out_base=0.02, out_proj=0.22, z_top=z_parapet_top - 0.24, h_corbel=0.28, w_corbel=0.18, mat_idx=0)
    add_corbel_brackets(bm, "+u", u_wing, 0.0, [-54.0 + k * 2.2 for k in range(8)],
                        out_base=0.02, out_proj=0.20, z_top=z_parapet_top - 0.24, h_corbel=0.26, w_corbel=0.16, mat_idx=0)
    add_corbel_brackets(bm, "+v", 0.0, v_wing, [-113.0 + k * 2.2 for k in range(8)],
                        out_base=0.02, out_proj=0.20, z_top=z_parapet_top - 0.24, h_corbel=0.26, w_corbel=0.16, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    block_b_obj = finalize_bmesh_object(
        bm, "Block_B_FSE", col, mat_list,
        confidence=cfg["confidence"],
        sources=cfg["sources"],
        notes="Phase 4 faithful Block B main building (45-deg chamfer portal, asymmetric 4-bay verandas, corner wraps, outer facades)",
    )

    # Child 1 & 2: Open Helical Spiral Stair Porticos (North & East)
    w_stair = float(bay["stair_tower_w_m"])
    proj_stair = float(bay["stair_tower_proj_m"])
    _build_spiral_stair_portico(
        "Block_B_Stair_North", u_wing, -34.0, -0.5 * math.pi, w_stair, proj_stair, depth_v,
        z_g0, g_h, l1_h, l2_h, cornice_h, block_b_obj, col, mat_list, mirror_helix=True,
    )
    _build_spiral_stair_portico(
        "Block_B_Stair_East", -92.8, v_wing, 0.0, w_stair, proj_stair, depth_v,
        z_g0, g_h, l1_h, l2_h, cornice_h, block_b_obj, col, mat_list, mirror_helix=False,
    )

    # Child 3 & 4: Dome & Roof Structures
    _build_roof_structures(cfg, z_roof, z_parapet_top, block_b_obj, col, mat_list)

    return block_b_obj
