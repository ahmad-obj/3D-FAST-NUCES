"""Phase 2 Refined Exterior: Block A (FAST School of Management).
Consumes calibrated metrology from measurements/campus_parameters.json."""
import bmesh
from core.gis_loader import load_campus_parameters, terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_cylinder_uv, add_turquoise_dome,
    add_recessed_window_wall, add_oriel_window_wall,
    add_solar_array, finalize_bmesh_object,
)


def _add_peach_portal(bm, face_dir, u_center, v_center, z_g0, z_g1, z_l1, z_l2,
                      outer_w=12.6, open_w=4.6, mat_brick=1, mat_teal=2, mat_glass=3,
                      mat_frame=4, mat_plaque=8, with_cupolas=False, mat_wall=0, add_plaque=False):
    """Build parameterized peach-brick entrance portal with 3x5 transom lattice & teal mosaic arch."""
    pier_w = (outer_w - open_w) * 0.5 - 0.65
    pier_w = max(1.6, pier_w)
    depth = 1.35
    col_off = outer_w * 0.5 - pier_w * 0.5

    if face_dir == '+u':
        p_u = u_center
        # Brick side piers & top lintel (tall vertical proportions matching fsm-photo-3.webp)
        add_uv_box(bm, p_u, v_center - col_off, depth, pier_w, z_g0, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, p_u, v_center + col_off, depth, pier_w, z_g0, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, p_u, v_center, depth, outer_w, z_l2 - 1.35, z_l2 + 0.35, mat_idx=mat_brick)
        # Continuous horizontal teal tile stripes across brick piers
        for zt in (z_g1 + 0.35, z_l1 + 0.35):
            add_uv_box(bm, p_u + depth * 0.51, v_center - col_off, 0.04, pier_w + 0.02, zt, zt + 0.22, mat_idx=mat_teal)
            add_uv_box(bm, p_u + depth * 0.51, v_center + col_off, 0.04, pier_w + 0.02, zt, zt + 0.22, mat_idx=mat_teal)
        # Inner teal mosaic frame & 3x5 transom lattice panels flanking doorway
        jamb_v = open_w * 0.5 + 0.30
        add_uv_box(bm, p_u - 0.15, v_center - jamb_v, 0.65, 0.55, z_g0, z_l1 + 1.15, mat_idx=mat_teal)
        add_uv_box(bm, p_u - 0.15, v_center + jamb_v, 0.65, 0.55, z_g0, z_l1 + 1.15, mat_idx=mat_teal)
        add_uv_box(bm, p_u - 0.15, v_center, 0.65, open_w + 1.15, z_l1 + 0.60, z_l1 + 1.15, mat_idx=mat_teal)
        add_uv_box(bm, p_u - 0.42, v_center, 0.14, open_w, z_g0, z_l1 + 0.60, mat_idx=mat_glass)
        # Upper transom grid above teal doorway
        add_uv_box(bm, p_u - 0.32, v_center, 0.12, outer_w - 2.0 * pier_w, z_l1 + 1.15, z_l2 - 1.35, mat_idx=mat_glass)
        for mv in (-jamb_v, jamb_v):
            add_uv_box(bm, p_u - 0.25, v_center + mv, 0.18, 0.12, z_l1 + 1.15, z_l2 - 1.35, mat_idx=mat_frame)
        if with_cupolas:
            for side in (-1.0, 1.0):
                cu_p, cv_p = p_u - 0.05, v_center + side * (outer_w * 0.5 + 0.45)
                add_cylinder_uv(bm, cu_p, cv_p, 0.68, z_g0, z_l2 + 0.10, segs=12, mat_idx=mat_wall)
                add_cylinder_uv(bm, cu_p, cv_p, 0.62, z_l2 + 0.10, z_l2 + 0.85, segs=10, mat_idx=mat_teal)
        if add_plaque:
            add_uv_box(bm, p_u + depth * 0.52, v_center - col_off - pier_w * 0.55, 0.05, 0.85, z_g0 + 1.7, z_g0 + 2.55, mat_idx=mat_plaque)
    elif face_dir == '-u':
        p_u = u_center
        add_uv_box(bm, p_u, v_center - col_off, depth, pier_w, z_g0, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, p_u, v_center + col_off, depth, pier_w, z_g0, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, p_u, v_center, depth, outer_w, z_l2 - 1.35, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, p_u + 0.35, v_center, 0.15, open_w, z_g0, z_l1 + 1.0, mat_idx=mat_glass)
        add_uv_box(bm, p_u + 0.20, v_center, 0.45, open_w + 0.9, z_l1 + 0.55, z_l1 + 1.10, mat_idx=mat_teal)
    elif face_dir == '+v':
        p_v = v_center
        add_uv_box(bm, u_center - col_off, p_v, pier_w, depth, z_g0, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, u_center + col_off, p_v, pier_w, depth, z_g0, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, u_center, p_v, outer_w, depth, z_l2 - 1.35, z_l2 + 0.35, mat_idx=mat_brick)
        add_uv_box(bm, u_center, p_v - 0.35, open_w, 0.15, z_g0, z_l1 + 1.0, mat_idx=mat_glass)
        add_uv_box(bm, u_center, p_v - 0.20, open_w + 0.9, 0.45, z_l1 + 0.55, z_l1 + 1.10, mat_idx=mat_teal)
        for zt in (z_g1 + 0.35, z_l1 + 0.35):
            add_uv_box(bm, u_center - col_off, p_v + depth * 0.51, pier_w + 0.02, 0.04, zt, zt + 0.22, mat_idx=mat_teal)
            add_uv_box(bm, u_center + col_off, p_v + depth * 0.51, pier_w + 0.02, 0.04, zt, zt + 0.22, mat_idx=mat_teal)


def build_block_a(col, mats, terrain_plane, params=None):
    """Build calibrated Block A (FSM) reading dimensions from measurements/campus_parameters.json."""
    if params is None:
        params = load_campus_parameters()["buildings"]["Block_A_FSM"]

    mat_list = [
        mats["sandstone"],       # 0
        mats["peach_brick"],     # 1
        mats["turquoise_tile"],  # 2
        mats["glass_green"],     # 3
        mats["frame_dark"],      # 4
        mats["solar_pv"],        # 5
        mats["steel"],           # 6
        mats["water_tank_blue"], # 7
        mats["plaque_white"],    # 8
        mats["paver_grey"],      # 9
    ]
    bm = bmesh.new()

    fp = params["footprint_uv"]
    uc, vc, su, sv = fp["uc"], fp["vc"], fp["su"], fp["sv"]
    u_min, u_max = uc - su * 0.5, uc + su * 0.5
    v_min, v_max = vc - sv * 0.5, vc + sv * 0.5

    cx, cy = uv_to_xy(uc, vc)
    z0 = terrain_z(cx, cy, terrain_plane) + params["plinth_offset_m"]
    z_g0 = z0 + params["plinth_step_h_m"]

    hs = params["heights_above_plinth_m"]
    z_g1 = z_g0 + hs["g_h"]
    z_l1 = z_g1 + hs["l1_h"]
    z_l2 = z_l1 + hs["l2_h"]
    z_l3 = z_l2 + hs["l3_h"]
    z_roof = z_l3 + hs["roof_overhang_h"]

    bays = params["bay_layout"]
    w_ori, h_ori = hs["window_oriel_w"], hs["window_oriel_h"]
    w_l3, h_l3 = hs["l3_window_w"], hs["l3_window_h"]
    bay_p = bays["wing_bay_pitch_m"]
    cp_hw = bays["center_pavilion_width_m"] * 0.5  # 12.0 m

    # 1. Ground Plinth & 3-Side Entrance Steps
    add_uv_box(bm, uc, vc, su + 0.8, sv + 0.8, z0 - 2.2, z_g0, mat_idx=0)
    for s in range(5):
        step_z = z_g0 - 0.02 - s * 0.17
        add_uv_box(bm, u_max + 0.65 + s * 0.55, vc, 0.65, 11.4, z0 - 0.5, step_z, mat_idx=9)
        add_uv_box(bm, u_min - 0.65 - s * 0.55, vc, 0.65, 10.6, z0 - 0.5, step_z, mat_idx=9)
        add_uv_box(bm, uc, v_max + 0.65 + s * 0.55, 10.6, 0.65, z0 - 0.5, step_z, mat_idx=9)

    # 2. Inner Core Structural Shell (leaves ground Lobby & Auditorium open for Phase 4 interiors)
    add_uv_box(bm, uc - 0.3, 40.5, su - 1.4, 29.0, z_g0, z_l1, mat_idx=0)
    add_uv_box(bm, uc - 0.3, 7.5, su - 1.4, 5.0, z_g0, z_l1, mat_idx=0)
    add_uv_box(bm, uc - 0.3, vc, su - 1.4, sv - 1.4, z_l1, z_l3, mat_idx=0)
    add_uv_box(bm, u_min + 1.2, 2.0, 1.8, 38.0, z_g0, z_l1, mat_idx=0)
    add_uv_box(bm, uc - 0.3, v_min + 1.2, su - 1.4, 1.8, z_g0, z_l1, mat_idx=0)

    # 3. East Courtyard Facade (+u): 5 South bays + 24m Center Pavilion (5 crown bays) + 5 North bays
    v_south_c = vc - cp_hw - 2.5 * bay_p - 0.6  # -6.125
    v_north_c = vc + cp_hw + 2.5 * bay_p + 0.6  # +42.325
    for v_wc in (v_south_c, v_north_c):
        # G floor shallow arched arcade bays
        add_recessed_window_wall(bm, '+u', u_max - 0.35, v_wc, bay_p, 0.7, z_g0, z_g1, 5, 2.55, 2.75, 0.25, 0, 4, 3)
        # L1 & L2 projecting bowed 3-facet oriel windows with continuous teal stripe
        add_oriel_window_wall(bm, '+u', u_max - 0.35, v_wc, bay_p, 0.7, z_g1, z_l1, 5, w_ori, h_ori, 0.88, 0, 4, 3, True, 2, oriel_proj=0.26)
        add_oriel_window_wall(bm, '+u', u_max - 0.35, v_wc, bay_p, 0.7, z_l1, z_l2, 5, w_ori, h_ori, 0.88, 0, 4, 3, True, 2, oriel_proj=0.26)
        # L3 wing rectangular recessed windows
        add_recessed_window_wall(bm, '+u', u_max - 0.35, v_wc, bay_p, 0.7, z_l2, z_l3, 5, w_l3, h_l3, 0.90, 0, 4, 3)

    # Central Pavilion (v = [vc-12.0, vc+12.0] projecting +0.65m proud of main wings on L3 with soffit corbels)
    # G, L1, L2 flanking winglet bays + narrow vertical sidelights abutting portal cupolas
    for sgn in (-1.0, 1.0):
        pv = vc + sgn * 9.8
        add_recessed_window_wall(bm, '+u', u_max - 0.20, pv, 3.6, 0.75, z_g0, z_g1, 1, 2.0, 2.6, 0.35, 0, 4, 3)
        add_oriel_window_wall(bm, '+u', u_max - 0.20, pv, 3.6, 0.75, z_g1, z_l1, 1, 1.85, h_ori, 0.88, 0, 4, 3, True, 2, oriel_proj=0.26)
        add_oriel_window_wall(bm, '+u', u_max - 0.20, pv, 3.6, 0.75, z_l1, z_l2, 1, 1.85, h_ori, 0.88, 0, 4, 3, True, 2, oriel_proj=0.26)
        # Narrow vertical sidelight window right outside portal turret (seen in fsm-photo-3.webp!)
        sv_sl = vc + sgn * 7.65
        add_recessed_window_wall(bm, '+u', u_max - 0.20, sv_sl, 1.45, 0.75, z_g0, z_g1, 1, bays["portal_sidelight_width_m"], 2.35, 0.40, 0, 4, 3)
        add_recessed_window_wall(bm, '+u', u_max - 0.20, sv_sl, 1.45, 0.75, z_g1, z_l1, 1, bays["portal_sidelight_width_m"], 1.85, 0.78, 0, 4, 3, True, 2)
        add_recessed_window_wall(bm, '+u', u_max - 0.20, sv_sl, 1.45, 0.75, z_l1, z_l2, 1, bays["portal_sidelight_width_m"], 1.85, 0.78, 0, 4, 3, True, 2)

    # Central Pavilion L3 projecting executive crown (5 bays: outer 4 + wider center double-window over portal)
    add_uv_box(bm, u_max + 0.35, vc, 1.4, bays["center_pavilion_width_m"] + 0.6, z_l2 - 0.25, z_l2 + 0.15, mat_idx=0)
    # Corbel brackets under L3 center overhang soffit
    for cv_cor in (-10.0, -6.2, -3.1, 0.0, 3.1, 6.2, 10.0):
        add_uv_box(bm, u_max + 0.45, vc + cv_cor, 0.75, 0.35, z_l2 - 0.60, z_l2 - 0.22, mat_idx=0)
    # Flanking 2+2 windows on L3 Center Pavilion
    add_recessed_window_wall(bm, '+u', u_max + 0.35, vc - 7.3, 4.6, 0.85, z_l2, z_l3, 2, 2.05, 1.85, 0.90, 0, 4, 3)
    add_recessed_window_wall(bm, '+u', u_max + 0.35, vc + 7.3, 4.6, 0.85, z_l2, z_l3, 2, 2.05, 1.85, 0.90, 0, 4, 3)
    # Wider central 2-mullion window directly above portal
    add_recessed_window_wall(bm, '+u', u_max + 0.35, vc, 5.2, 0.85, z_l2, z_l3, 1, 3.35, 1.85, 0.90, 0, 4, 3)

    # 4. East Peach-Brick Portal & Outer Framing Columns
    _add_peach_portal(
        bm, '+u', u_max + 0.42, vc, z_g0, z_g1, z_l1, z_l2,
        outer_w=bays["portal_outer_width_m"], open_w=bays["portal_opening_width_m"],
        with_cupolas=True, mat_wall=0, add_plaque=True,
    )
    # Outer tall cylindrical columns at v = vc +- 12.0m (plus stub columns over brick portal corners)
    for col_v in (vc - cp_hw, vc + cp_hw):
        add_cylinder_uv(bm, u_max + 0.55, col_v, 0.46, z_g0, z_l2 - 0.25, segs=12, mat_idx=0)
        add_cylinder_uv(bm, u_max + 0.55, col_v, 0.52, z_l2 - 0.65, z_l2 - 0.30, segs=12, mat_idx=2)

    # 5. Four Corner 2-Story Dark-Glass Stair/Corner Bays (flush wrapped corners, not bulky exterior slabs!)
    for corner_u, sgn_u in ((u_max - 0.12, 1.0), (u_min + 0.12, -1.0)):
        for corner_v, sgn_v in ((v_max - 0.9, 1.0), (v_min + 0.9, -1.0)):
            add_uv_box(bm, corner_u + sgn_u * 0.02, corner_v, 0.9, 1.85, z_g1, z_l2 - 0.05, mat_idx=4)
            add_uv_box(bm, corner_u + sgn_u * 0.06, corner_v, 0.85, 1.65, z_g1 + 0.12, z_l2 - 0.15, mat_idx=3)

    # 6. North Facade (+v at v_max) & West Rear Facade (-u at u_min) with Portals (seen in tour_px1/f_001.jpg)
    for side_u in (uc - 10.6, uc + 10.6):
        add_recessed_window_wall(bm, '+v', side_u, v_max - 0.3, 4.4, 0.6, z_g0, z_g1, 2, 2.2, 2.4, 0.45, 0, 4, 3)
        add_oriel_window_wall(bm, '+v', side_u, v_max - 0.3, 4.4, 0.6, z_g1, z_l1, 2, w_ori, h_ori, 0.85, 0, 4, 3, True, 2, oriel_proj=0.22)
        add_oriel_window_wall(bm, '+v', side_u, v_max - 0.3, 4.4, 0.6, z_l1, z_l2, 2, w_ori, h_ori, 0.85, 0, 4, 3, True, 2, oriel_proj=0.22)
        add_recessed_window_wall(bm, '+v', side_u, v_max - 0.3, 4.4, 0.6, z_l2, z_l3, 2, w_l3, h_l3, 0.90, 0, 4, 3)
    _add_peach_portal(bm, '+v', uc, v_max + 0.35, z_g0, z_g1, z_l1, z_l2, outer_w=10.8, open_w=4.4, mat_wall=0)
    add_recessed_window_wall(bm, '+v', uc, v_max + 0.25, 4.2, 0.75, z_l2, z_l3, 3, 2.1, 1.85, 0.90, 0, 4, 3)

    # West Elevation (-u at u_min): 5 South bays + West Portal + 5 North bays
    for v_wc in (v_south_c, v_north_c):
        add_recessed_window_wall(bm, '-u', u_min + 0.35, v_wc, bay_p, 0.7, z_g0, z_g1, 5, 2.2, 2.4, 0.45, 0, 4, 3)
        add_recessed_window_wall(bm, '-u', u_min + 0.35, v_wc, bay_p, 0.7, z_g1, z_l1, 5, w_ori, h_ori, 0.88, 0, 4, 3, True, 2)
        add_recessed_window_wall(bm, '-u', u_min + 0.35, v_wc, bay_p, 0.7, z_l1, z_l2, 5, w_ori, h_ori, 0.88, 0, 4, 3, True, 2)
        add_recessed_window_wall(bm, '-u', u_min + 0.35, v_wc, bay_p, 0.7, z_l2, z_l3, 5, w_l3, h_l3, 0.90, 0, 4, 3)
    _add_peach_portal(bm, '-u', u_min - 0.35, vc, z_g0, z_g1, z_l1, z_l2, outer_w=11.0, open_w=4.4, mat_wall=0)
    add_recessed_window_wall(bm, '-u', u_min - 0.25, vc, 4.6, 0.75, z_l2, z_l3, 5, 2.0, 1.85, 0.90, 0, 4, 3)

    # 7. Overhanging Flat Roof Eave Cornice (NO drum-hiding tall parapet!) + Solar + Dome at calibrated u=-128.5
    add_uv_box(bm, uc, vc, su + 1.8, sv + 1.8, z_l3 - 0.05, z_roof, mat_idx=0)
    add_uv_box(bm, u_max + 0.45, vc, 1.4, bays["center_pavilion_width_m"] + 1.8, z_l3 - 0.05, z_roof + 0.12, mat_idx=0)
    # Low 0.22m gravel stop curb around perimeter
    add_uv_box(bm, u_max + 0.70, vc, 0.28, sv + 1.6, z_roof, z_roof + 0.22, mat_idx=0)
    add_uv_box(bm, u_min - 0.70, vc, 0.28, sv + 1.6, z_roof, z_roof + 0.22, mat_idx=0)

    # Iconic Turquoise Ribbed Dome centered at u=-128.5 (over East Center Pavilion roof, calibrated!)
    dm = params["dome"]
    add_turquoise_dome(bm, dm["center_u"], dm["center_v"], z_roof, radius=dm["radius_m"], drum_h=dm["drum_h_m"],
                       mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=2, cap_h=dm.get("cap_h_m"))

    # Rooftop Solar PV Arrays + Blue Water Tanks
    add_solar_array(bm, u_min + 2.5, u_max - 2.5, v_min + 3.0, vc - 8.5, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)
    add_solar_array(bm, u_min + 2.5, u_max - 2.5, vc + 8.5, v_max - 3.0, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)
    for tv in (vc - 7.0, vc - 9.0):
        add_cylinder_uv(bm, dm["center_u"] + 4.5, tv, 0.85, z_roof, z_roof + 1.9, segs=12, mat_idx=7)

    return finalize_bmesh_object(
        bm, "Block_A_FSM", col, mat_list,
        confidence=params["confidence"],
        sources=params["sources"],
        notes="Phase 2 calibrated 15-bay (5+5+5) facade, bowed oriel windows, East/West/North portals, corner 2-story glazing, drum-clear dome at u=-128.5"
    )
