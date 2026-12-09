"""Phase 2 Refined Exterior: Block B (FAST School of Engineering).
Consumes calibrated metrology from measurements/campus_parameters.json."""
import math
import bmesh
from core.gis_loader import load_campus_parameters, terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_local_box, add_cylinder_uv, add_turquoise_dome,
    add_recessed_window_wall, add_veranda_wing_local, add_solar_array,
    add_oriented_strut, uv_point_3d, finalize_bmesh_object,
)


def add_helical_stair_tower(bm, cu, cv, z0, floor_hs, radius, mat_conc, mat_rail, mat_teal):
    """Build open circular spiral staircase portico with teal bands and roof corner mini-cupolas."""
    total_h = sum(floor_hs)
    add_cylinder_uv(bm, cu, cv, 0.50, z0, z0 + total_h + 0.4, segs=12, mat_idx=mat_conc)
    r_p = radius + 0.65
    for su, sv in ((-r_p, -r_p), (r_p, -r_p), (r_p, r_p), (-r_p, r_p)):
        add_uv_box(bm, cu + su, cv + sv, 0.78, 0.78, z0, z0 + total_h + 0.6, mat_idx=mat_conc)
        for z_off in (floor_hs[0] * 0.55, floor_hs[0] + floor_hs[1] * 0.55):
            add_uv_box(bm, cu + su, cv + sv, 0.81, 0.81, z0 + z_off, z0 + z_off + 0.16, mat_idx=mat_teal)
    add_uv_box(bm, cu, cv, r_p * 2 + 0.9, r_p * 2 + 0.9, z0 + total_h, z0 + total_h + 0.75, mat_idx=mat_conc)
    # Corner roof teal domelets seen in walk_6p8/f_017.jpg
    for su, sv in ((r_p, r_p), (r_p, -r_p), (-r_p, r_p)):
        add_cylinder_uv(bm, cu + su, cv + sv, 0.55, z0 + total_h + 0.75, z0 + total_h + 1.30, segs=10, mat_idx=mat_teal)

    n_steps = 44
    ang_start = -math.pi * 0.25
    ang_span = math.pi * 3.2
    prev_outer = None
    for i in range(n_steps):
        t = i / float(n_steps)
        a = ang_start + t * ang_span
        zz = z0 + t * (total_h - 0.6)
        r_mid = radius * 0.62
        pu = cu + r_mid * math.cos(a)
        pv = cv + r_mid * math.sin(a)
        add_uv_box(bm, pu, pv, 0.95, 0.45, zz, zz + 0.22, mat_idx=mat_conc)
        ou = cu + (radius - 0.15) * math.cos(a)
        ov = cv + (radius - 0.15) * math.sin(a)
        cur_outer = uv_point_3d(ou, ov, zz + 1.05)
        if prev_outer is not None:
            add_oriented_strut(bm, prev_outer, cur_outer, 0.08, 0.12, mat_idx=mat_rail)
        if i % 2 == 0:
            add_uv_box(bm, ou, ov, 0.06, 0.06, zz + 0.15, zz + 1.05, mat_idx=mat_rail)
        prev_outer = cur_outer


def _add_chamfered_portal_b(bm, cu, cv, theta_rad, width_x, z_g0, z_g1, z_l1, z_l2,
                            mat_wall, mat_brick, mat_teal, mat_glass, mat_frame, mat_plaque, z_plinth_bot=0.0):
    """Build Block B 45-deg chamfered center portal bay seamlessly bridging West & South veranda wings."""
    # Backing wall + closed corner plinth under portal (zero dark gap at portal threshold!)
    add_local_box(bm, cu, cv, theta_rad, 0.0, -2.25, z_g0, z_l2 + 0.5, width_x + 0.6, 4.5, mat_idx=mat_wall)
    add_local_box(bm, cu, cv, theta_rad, 0.0, 0.0, z_plinth_bot, z_g0, width_x + 1.2, 3.6, mat_idx=mat_wall)
    # 4-step courtyard entrance podium stairs in front of chamfer portal
    for s in range(4):
        add_local_box(bm, cu, cv, theta_rad, 0.0, 1.4 + s * 0.45, z_plinth_bot, z_g0 - s * 0.14, 11.4, 0.50, mat_idx=mat_wall)
    # Continuous L2 glazed clerestory band above portal brick frame
    add_local_box(bm, cu, cv, theta_rad, 0.0, 0.12, z_l1 + 1.9, z_l2 - 0.05, width_x - 1.0, 0.22, mat_idx=mat_glass)
    add_local_box(bm, cu, cv, theta_rad, 0.0, 0.28, z_l2 - 0.05, z_l2 + 0.65, width_x + 0.8, 1.35, mat_idx=mat_wall)

    # Terracotta brick frame (10.2m wide x tall)
    bw = 10.2
    pier_w = 2.05
    open_w = 4.2
    col_off = bw * 0.5 - pier_w * 0.5
    add_local_box(bm, cu, cv, theta_rad, -col_off, 0.45, z_g0, z_l1 + 1.95, pier_w, 1.3, mat_idx=mat_brick)
    add_local_box(bm, cu, cv, theta_rad, +col_off, 0.45, z_g0, z_l1 + 1.95, pier_w, 1.3, mat_idx=mat_brick)
    add_local_box(bm, cu, cv, theta_rad, 0.0, 0.45, z_l1 + 0.85, z_l1 + 1.95, bw, 1.3, mat_idx=mat_brick)
    for zt in (z_g1 + 0.25, z_l1 + 0.25):
        add_local_box(bm, cu, cv, theta_rad, -col_off, 1.11, zt, zt + 0.20, pier_w + 0.02, 0.04, mat_idx=mat_teal)
        add_local_box(bm, cu, cv, theta_rad, +col_off, 1.11, zt, zt + 0.20, pier_w + 0.02, 0.04, mat_idx=mat_teal)
    # Recessed teal mosaic border & doorway + upper transom grid
    jamb_x = open_w * 0.5 + 0.28
    add_local_box(bm, cu, cv, theta_rad, -jamb_x, 0.15, z_g0, z_l1 + 0.15, 0.52, 0.6, mat_idx=mat_teal)
    add_local_box(bm, cu, cv, theta_rad, +jamb_x, 0.15, z_g0, z_l1 + 0.15, 0.52, 0.6, mat_idx=mat_teal)
    add_local_box(bm, cu, cv, theta_rad, 0.0, 0.15, z_l1 - 0.35, z_l1 + 0.15, open_w + 1.05, 0.6, mat_idx=mat_teal)
    add_local_box(bm, cu, cv, theta_rad, 0.0, -0.05, z_g0, z_l1 - 0.35, open_w, 0.14, mat_idx=mat_glass)
    add_local_box(bm, cu, cv, theta_rad, 0.0, 0.05, z_l1 + 0.15, z_l1 + 0.85, bw - 2 * pier_w, 0.12, mat_idx=mat_glass)
    # Flanking cylindrical columns with mini-cupolas + outer bend columns + "B" plaque
    c_s, s_s = math.cos(theta_rad), math.sin(theta_rad)
    for ox, oy, r_c, top_z, has_cap in (
        (-bw * 0.5 - 0.55, 0.45, 0.56, z_l1 + 1.75, True),
        (+bw * 0.5 + 0.55, 0.45, 0.56, z_l1 + 1.75, True),
        (-width_x * 0.5, 0.25, 0.42, z_l2 - 0.1, False),
        (+width_x * 0.5, 0.25, 0.42, z_l2 - 0.1, False),
    ):
        pu = cu + ox * c_s - oy * s_s
        pv = cv + ox * s_s + oy * c_s
        add_cylinder_uv(bm, pu, pv, r_c, z_g0, top_z, segs=12, mat_idx=mat_wall)
        if has_cap:
            add_cylinder_uv(bm, pu, pv, r_c * 0.9, top_z, top_z + 0.70, segs=10, mat_idx=mat_teal)
        else:
            add_cylinder_uv(bm, pu, pv, r_c * 1.12, top_z - 0.35, top_z, segs=12, mat_idx=mat_teal)
    add_local_box(bm, cu, cv, theta_rad, -col_off - pier_w * 0.60, 1.12, z_g0 + 1.5, z_g0 + 2.35, 0.82, 0.06, mat_idx=mat_plaque)


def build_block_b(col, mats, terrain_plane, params=None):
    """Build calibrated Block B (FSE) with 45-deg chamfered courtyard portal,
    4-bay deep-recessed arched verandas, dual open spiral stair porticos, 2nd dome & solar roof."""
    if params is None:
        params = load_campus_parameters()["buildings"]["Block_B_FSE"]

    mat_list = [
        mats["sandstone"],       # 0
        mats["peach_brick"],     # 1
        mats["turquoise_tile"],  # 2
        mats["glass_green"],     # 3
        mats["frame_dark"],      # 4
        mats["solar_pv"],        # 5
        mats["steel"],           # 6
        mats["turf_green"],      # 7
        mats["plaque_white"],    # 8
        mats["wood_warm"],       # 9
        mats["red_brick"],       # 10
        mats["paver_grey"],      # 11
        mats["water_fountain"],  # 12
    ]
    bm = bmesh.new()

    ob = params["outer_bounds_uv"]
    cg = params["courtyard_geometry"]
    hs = params["heights_above_plinth_m"]
    dm = params["dome"]

    cx, cy = uv_to_xy(-122.0, -56.0)
    z0 = terrain_z(cx, cy, terrain_plane) + 0.35
    z_g0 = z0 + hs["plinth_h"]
    z_g1 = z_g0 + hs["g_h"]
    z_l1 = z_g1 + hs["l1_h"]
    z_l2 = z_l1 + hs["l2_h"]
    z_roof = z_l2 + hs["cornice_h"]

    # 1. Plinths & Structural Rear Cores split strictly at v = -68.0 (ZERO coplanar Z-fighting overlap!)
    # West Arm North of -68.0: u=[-149.4, -126.4], v=[-68.0, -21.5] (46.5m)
    # South Arm Full Width:    u=[-149.4, -79.0],  v=[-87.0, -68.0] (19.0m)
    add_uv_box(bm, -137.9, -44.75, 23.0, 46.5, z0 - 2.2, z_g0, mat_idx=0)
    add_uv_box(bm, -114.2, -77.5,  70.4, 19.0, z0 - 2.2, z_g0, mat_idx=0)

    add_uv_box(bm, -137.9, -44.75, 23.0, 46.5, z_g0, z_roof, mat_idx=0)
    add_uv_box(bm, -114.2, -77.5,  70.4, 19.0, z_g0, z_roof, mat_idx=0)

    # Outer facades (-u West, -v South, +u East tip)
    for (fdir, cu, cv, pitch, n_bays) in (
        ('-u', -149.1, -54.25, 5.2, 11),
        ('-v', -114.2, -86.7,  5.2, 12),
        ('+u',  -79.3, -77.5,  4.4, 4),
    ):
        add_recessed_window_wall(bm, fdir, cu, cv, pitch, 0.65, z_g0, z_g1, n_bays, 2.1, 1.85, 0.90, 0, 4, 3)
        add_recessed_window_wall(bm, fdir, cu, cv, pitch, 0.65, z_g1, z_l1, n_bays, 2.1, 1.85, 0.85, 0, 4, 3)
        add_recessed_window_wall(bm, fdir, cu, cv, pitch, 0.65, z_l1, z_l2, n_bays, 2.1, 1.85, 0.85, 0, 4, 3)

    # 3. True 45-Degree Chamfered Courtyard Center Portal Bay bridging (-124.0, -56.0) <-> (-114.4, -65.6)
    ch_u, ch_v = cg["chamfer_portal_center_uv"]
    _add_chamfered_portal_b(
        bm, ch_u, ch_v, -math.pi * 0.25, cg["chamfer_width_m"],
        z_g0, z_g1, z_l1, z_l2,
        mat_wall=0, mat_brick=1, mat_teal=2, mat_glass=3, mat_frame=4, mat_plaque=8, z_plinth_bot=z0 - 1.2,
    )

    # 4. Two Symmetrical 4-Bay Deep-Recessed Arched Corridor Veranda Wings meeting the chamfer endpoints cleanly
    wl = cg.get("wing_length_m", 19.6)
    add_veranda_wing_local(
        bm, -124.0, -56.0 + wl * 0.5, -math.pi * 0.5, length_x=wl, depth_veranda=cg["veranda_recess_depth_m"],
        z_g0=z_g0, g_h=hs["g_h"], l1_h=hs["l1_h"], l2_h=hs["l2_h"],
        num_bays=cg["wing_arch_bays_each"], mat_wall=0, mat_brick=1, mat_teal=2, mat_glass=3, mat_frame=4,
    )
    add_veranda_wing_local(
        bm, -114.4 + wl * 0.5, -65.6, 0.0, length_x=wl, depth_veranda=cg["veranda_recess_depth_m"],
        z_g0=z_g0, g_h=hs["g_h"], l1_h=hs["l1_h"], l2_h=hs["l2_h"],
        num_bays=cg["wing_arch_bays_each"], mat_wall=0, mat_brick=1, mat_teal=2, mat_glass=3, mat_frame=4,
    )

    # Intermediate full-height courtyard cylindrical columns at bay 1-to-2 split (3 bays out = 0.75 * wl)
    for cu_col, cv_col in ((-123.3, -56.0 + wl * 0.75), (-114.4 + wl * 0.75, -64.8)):
        add_cylinder_uv(bm, cu_col, cv_col, 0.44, z_g0, z_l2 - 0.1, segs=12, mat_idx=0)
        add_cylinder_uv(bm, cu_col, cv_col, 0.50, z_l2 - 0.45, z_l2 - 0.1, segs=12, mat_idx=2)

    # 5. DUAL Open Helical Staircase Porticos at North end (-123.0, -26.5) and East end (-83.8, -65.5)
    fhs = [hs["g_h"], hs["l1_h"], hs["l2_h"]]
    add_helical_stair_tower(bm, *cg["stair_tower_north_uv"], z_g0, fhs, radius=3.0, mat_conc=0, mat_rail=9, mat_teal=2)
    add_helical_stair_tower(bm, *cg["stair_tower_east_uv"], z_g0, fhs, radius=3.0, mat_conc=0, mat_rail=9, mat_teal=2)

    # 6. Covered Pedestrian Link between Block A & Block B (u=-120.0, v=-21.2)
    add_uv_box(bm, -120.0, -21.2, 4.2, 10.5, z_g0 + 3.1, z_g0 + 3.4, mat_idx=7)
    for pv_l in (-25.2, -21.2, -17.2):
        add_cylinder_uv(bm, -118.4, pv_l, 0.14, z_g0, z_g0 + 3.1, segs=8, mat_idx=6)

    # 6b. Block B Courtyard Paved Cross-Paths & Central Fountain (G-09, seen in fse-photo-2, walk_omh/f_010, tour_0w/f_028)
    bf_u, bf_v = -104.5, -49.5
    z_bc = terrain_z(*uv_to_xy(bf_u, bf_v), terrain_plane) + 0.16
    add_uv_box(bm, bf_u, bf_v, 28.0, 2.4, z_bc - 0.3, z_bc + 0.03, mat_idx=11)
    add_uv_box(bm, bf_u, bf_v, 2.4, 28.0, z_bc - 0.3, z_bc + 0.04, mat_idx=11)
    add_uv_box(bm, bf_u, bf_v, 7.6, 7.6, z_bc - 0.3, z_bc + 0.06, mat_idx=11)
    add_uv_box(bm, bf_u, bf_v, 4.4, 4.4, z_bc + 0.06, z_bc + 0.42, mat_idx=10)
    add_uv_box(bm, bf_u, bf_v, 3.8, 3.8, z_bc + 0.08, z_bc + 0.36, mat_idx=2)
    add_uv_box(bm, bf_u, bf_v, 3.6, 3.6, z_bc + 0.10, z_bc + 0.32, mat_idx=12)
    add_cylinder_uv(bm, bf_u, bf_v, 0.28, z_bc + 0.12, z_bc + 1.85, segs=10, mat_idx=0)
    add_cylinder_uv(bm, bf_u, bf_v, 0.95, z_bc + 0.85, z_bc + 1.00, segs=12, mat_idx=0)
    add_cylinder_uv(bm, bf_u, bf_v, 0.55, z_bc + 1.45, z_bc + 1.58, segs=12, mat_idx=0)

    # 6c. Block B Outer West Ground-Level Carport Canopy (walk_6p8/f_017)
    add_uv_box(bm, -152.2, -62.0, 5.4, 24.0, z0 + 2.8, z0 + 3.05, mat_idx=6)
    for pv_w in (-72.0, -65.0, -58.0, -51.0):
        add_uv_box(bm, -154.6, pv_w, 0.16, 0.16, z0 - 0.2, z0 + 2.8, mat_idx=6)

    # 7. 2nd Turquoise Dome (tall 3.1m blue-glass drum) behind chamfered portal + Tilted Solar Arrays
    add_turquoise_dome(bm, dm["center_u"], dm["center_v"], z_roof, radius=dm["radius_m"], drum_h=dm["drum_h_m"],
                       mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=2, cap_h=dm.get("cap_h_m"))
    add_solar_array(bm, -147.0, -127.0, -58.0, -24.0, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)
    add_solar_array(bm, -120.0, -82.0, -84.5, -68.5, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=False)

    return finalize_bmesh_object(
        bm, "Block_B_FSE", col, mat_list,
        confidence=params["confidence"],
        sources=params["sources"],
        notes="Phase 2 45-deg chamfered center portal, 4-bay recessed arched verandas with jali/mashrabiya, dual spiral stair porticos, calibrated 3.1m drum dome"
    )
