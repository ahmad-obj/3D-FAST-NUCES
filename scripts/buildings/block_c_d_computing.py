"""Phase 3 Detailed Exterior: Block C (2019) & Block D (2025) + Skybridges + West Pergola Courtyard."""
import math
import bmesh
from core.gis_loader import terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_oriented_strut, add_recessed_window_wall,
    add_solar_array, uv_point_3d, finalize_bmesh_object,
)


def _add_curtain_wall_3x3(bm, face_dir, cu, cv, width, z0, z1, mat_frame, mat_glass):
    """Build a 3-pane x 3-story recessed dark-green glass curtain wall bay."""
    h = z1 - z0
    if face_dir == '+v':
        add_uv_box(bm, cu, cv - 0.15, width, 0.12, z0, z1, mat_idx=mat_glass)
        # Vertical mullions (4)
        for k in range(4):
            mu = cu - width * 0.5 + width * k / 3.0
            add_uv_box(bm, mu, cv - 0.04, 0.14, 0.18, z0, z1, mat_idx=mat_frame)
        # Horizontal transoms (4)
        for k in range(4):
            mz = z0 + h * k / 3.0
            add_uv_box(bm, cu, cv - 0.04, width, 0.18, mz - 0.07, mz + 0.07, mat_idx=mat_frame)


def build_block_c(col, mats, terrain_plane):
    """Build Block C (2019 Computing Tower) with 10 diagonal V-struts, L2 terrace canopy,
    open corner balconies, twin 3x3 curtain walls, rooftop solar, and West pergola patio."""
    mat_list = [
        mats["comp_white"],    # 0
        mats["glass_green"],   # 1
        mats["frame_dark"],    # 2
        mats["canopy_white"],  # 3
        mats["steel"],         # 4
        mats["solar_pv"],      # 5
        mats["red_brick"],     # 6
        mats["picnic_green"],  # 7
        mats["plaque_white"],  # 8
        mats["paver_grey"],    # 9
    ]
    bm = bmesh.new()

    # Exact OSM footprint: u=[-72.17, -9.47] (62.7m), v=[-82.73, -54.96] (27.77m)
    uc, vc = -40.82, -68.85
    su, sv = 62.7, 27.77
    u_min, u_max = uc - su * 0.5, uc + su * 0.5
    v_min, v_max = vc - sv * 0.5, vc + sv * 0.5

    z0 = terrain_z(*uv_to_xy(uc, v_max), terrain_plane) + 0.25

    # Vertical Story Datum (8 levels total: B1 + G/L1 double-height + L2 terrace + L3-L4 + L5-L7 + L8 penthouse)
    z_plaza = z0
    z_g0 = z0 + 0.45
    z_g2 = z_g0 + 7.2    # Double-height colonnade (G + L1)
    z_l2_top = z_g2 + 3.8  # Level 2 open terrace
    z_l3_top = z_l2_top + 3.6  # Level 3
    z_l4_top = z_l3_top + 3.6  # Level 4 (cornice ledge)
    z_l7_top = z_l4_top + 11.1  # Levels 5, 6, 7 (3 upper floors, 3.7m each)
    z_roof = z_l7_top + 0.6

    # 1. Red-brick North Plaza (v = -55 to -45.5) + Hollow Basement Foundation Walls (leaving B1 Cafeteria interior clear!)
    add_uv_box(bm, uc, -50.2, su + 4.0, 9.6, z_plaza - 1.2, z_plaza + 0.2, mat_idx=6)
    # Basement floor slab & perimeter walls (hollow inside u=[-68,-14], v=[-80,-58], z_plaza-3.6 .. z_g0)
    add_uv_box(bm, uc, vc, su, sv, z_plaza - 4.2, z_plaza - 3.6, mat_idx=0)
    add_uv_box(bm, uc, v_min + 0.6, su, 1.2, z_plaza - 3.6, z_g0, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.6, su, 1.2, z_plaza - 3.6, z_g0, mat_idx=0)
    add_uv_box(bm, u_min + 0.5, vc, 1.0, sv, z_plaza - 3.6, z_g0, mat_idx=0)
    add_uv_box(bm, u_max - 0.6, vc, 1.2, sv, z_plaza - 3.6, z_g0, mat_idx=0)
    # Ground floor slab over B1 Cafeteria (thickness 0.35m -> clears cafeteria ceiling at z_plaza)
    add_uv_box(bm, uc, vc, su, sv, z_plaza + 0.1, z_g0, mat_idx=0)

    # 2. Ground & Level 1 Double-Height Base (full footprint, recessed front glass colonnade + 10 diagonal struts)
    # Back/Core mass for G+L1
    add_uv_box(bm, uc, vc - 1.2, su - 1.2, sv - 3.6, z_g0, z_g2, mat_idx=0)
    # Corner portal piers (West & East open drive/walkway portals at ends)
    add_uv_box(bm, u_min + 2.4, v_max - 1.0, 4.8, 2.0, z_g0, z_g2, mat_idx=0)
    add_uv_box(bm, u_max - 2.4, v_max - 1.0, 4.8, 2.0, z_g0, z_g2, mat_idx=0)
    # Front (North) double-height vertical glass slits (10 tall bays across u=[-66, -15])
    for b in range(10):
        bu = -65.5 + b * 5.45
        add_uv_box(bm, bu - 1.5, v_max - 1.6, 1.4, 0.8, z_g0, z_g2, mat_idx=0)
        add_uv_box(bm, bu + 1.5, v_max - 1.6, 1.4, 0.8, z_g0, z_g2, mat_idx=0)
        add_uv_box(bm, bu, v_max - 1.9, 2.5, 0.15, z_g0 + 0.3, z_g2 - 0.3, mat_idx=1)
        # Iconic Diagonal V-Strut anchoring from L2 edge out/down to red-brick plaza (seen in drone_wm8/frame_020)
        p_top = uv_point_3d(bu, v_max - 0.2, z_g2 - 0.2)
        p_bot = uv_point_3d(bu, v_max + 2.8, z_plaza + 0.2)
        add_oriented_strut(bm, p_bot, p_top, 0.28, 0.32, mat_idx=0)

    # 3. Level 2 Open Terrace + White Slanted Canopy Awning
    add_uv_box(bm, uc, vc - 1.8, su - 1.6, sv - 4.4, z_g2, z_l2_top, mat_idx=0)
    # Recessed glazed terrace back wall + stainless rail
    add_uv_box(bm, uc, v_max - 3.6, su - 14.0, 0.18, z_g2 + 0.2, z_l2_top - 0.3, mat_idx=1)
    add_uv_box(bm, uc, v_max - 0.4, su - 12.0, 0.08, z_g2 + 0.9, z_g2 + 1.0, mat_idx=4)
    # Slanted white canopy roof over L2 terrace + flanking end canopies
    for cu_can, w_can in ((uc, su - 14.0), (u_min + 4.0, 7.2), (u_max - 4.0, 7.2)):
        p0 = uv_point_3d(cu_can - w_can * 0.5, v_max + 0.3, z_g2 + 2.7)
        p1 = uv_point_3d(cu_can + w_can * 0.5, v_max + 0.3, z_g2 + 2.7)
        p2 = uv_point_3d(cu_can + w_can * 0.5, v_max - 3.6, z_l2_top - 0.1)
        p3 = uv_point_3d(cu_can - w_can * 0.5, v_max - 3.6, z_l2_top - 0.1)
        f = bm.faces.new([bm.verts.new(p) for p in (p0, p1, p2, p3)])
        f.material_index = 3
        add_uv_box(bm, cu_can - w_can * 0.45, v_max - 0.2, 0.22, 0.22, z_g2, z_g2 + 2.7, mat_idx=4)
        add_uv_box(bm, cu_can + w_can * 0.45, v_max - 0.2, 0.22, 0.22, z_g2, z_g2 + 2.7, mat_idx=4)

    # 4. Levels 3 & 4 (Recessed 2.2m back from front colonnade; Level 3 hollow inside for H.U. Beg Library!)
    v_main_max = v_max - 2.0
    v_main_c = (v_min + v_main_max) * 0.5
    d_main = v_main_max - v_min
    # Floor slab at z_l2_top + solid Level 4 core; Level 3 stays hollow inside perimeter window walls!
    add_uv_box(bm, uc, v_main_c - 0.4, su - 1.2, d_main - 0.8, z_l2_top - 0.1, z_l2_top + 0.2, mat_idx=0)
    add_uv_box(bm, uc, v_main_c - 0.4, su - 1.2, d_main - 0.8, z_l3_top, z_l4_top, mat_idx=0)
    add_recessed_window_wall(bm, '+v', uc, v_main_max - 0.3, 4.3, 0.6, z_l2_top, z_l3_top, 13, 2.1, 1.85, 0.85, 0, 2, 1)
    add_recessed_window_wall(bm, '+v', uc, v_main_max - 0.3, 4.3, 0.6, z_l3_top, z_l4_top - 0.3, 13, 2.1, 1.85, 0.85, 0, 2, 1)
    # Deep horizontal cornice ledge above Level 4
    add_uv_box(bm, uc, v_main_c, su + 0.8, d_main + 0.8, z_l4_top - 0.35, z_l4_top + 0.15, mat_idx=0)

    # 5. Levels 5, 6, 7 — Flanking Corner Towers (with open side loggias!) + Central Recessed Twin 3x3 Curtain Walls
    tower_w = 11.5
    # West & East Corner Towers (projecting slightly forward to v_main_max + 0.5)
    for tu in (u_min + tower_w * 0.5, u_max - tower_w * 0.5):
        # Tower solid front corner mass + open side balconies (seen in campus-1.webp & frame_020)
        add_uv_box(bm, tu, v_main_c, tower_w - 0.6, d_main - 0.4, z_l4_top, z_l7_top, mat_idx=0)
        # Front vertical window column on inner half of each tower
        inner_u = tu + (2.8 if tu < uc else -2.8)
        for fl in range(3):
            fz0 = z_l4_top + fl * 3.7
            add_recessed_window_wall(bm, '+v', inner_u, v_main_max - 0.1, 3.2, 0.6, fz0, fz0 + 3.7, 1, 1.9, 2.1, 0.75, 0, 2, 1)
        # Outer open corner loggia cutouts (visible balcony floors & railings on West/East edges)
        outer_sign = -1.0 if tu < uc else 1.0
        for fl in range(3):
            fz0 = z_l4_top + fl * 3.7
            add_uv_box(bm, tu + outer_sign * (tower_w * 0.5 - 0.25), v_main_max - 1.5, 0.6, 2.4, fz0, fz0 + 0.25, mat_idx=0)
            add_uv_box(bm, tu + outer_sign * (tower_w * 0.5 - 0.25), v_main_max - 1.5, 0.08, 2.4, fz0 + 0.9, fz0 + 1.0, mat_idx=4)

    # Central Section between Towers (width ~ 39.7m): 2 window bays + 3x3 curtain + 3 window bays + 3x3 curtain + 2 window bays
    v_rec_front = v_main_max - 1.4
    add_uv_box(bm, uc, (v_min + v_rec_front) * 0.5, su - 2 * tower_w, v_rec_front - v_min, z_l4_top, z_l7_top, mat_idx=0)
    # 3 central window bays (3 floors)
    for fl in range(3):
        fz0 = z_l4_top + fl * 3.7
        add_recessed_window_wall(bm, '+v', uc, v_rec_front - 0.2, 3.0, 0.5, fz0, fz0 + 3.7, 3, 1.7, 2.1, 0.75, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc - 16.5, v_rec_front - 0.2, 2.8, 0.5, fz0, fz0 + 3.7, 2, 1.6, 2.1, 0.75, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc + 16.5, v_rec_front - 0.2, 2.8, 0.5, fz0, fz0 + 3.7, 2, 1.6, 2.1, 0.75, 0, 2, 1)
    # Twin 3x3 green glass curtain walls
    _add_curtain_wall_3x3(bm, '+v', uc - 9.0, v_rec_front + 0.1, 8.6, z_l4_top + 0.2, z_l7_top - 0.2, 2, 1)
    _add_curtain_wall_3x3(bm, '+v', uc + 9.0, v_rec_front + 0.1, 8.6, z_l4_top + 0.2, z_l7_top - 0.2, 2, 1)
    # Vertical architectural fin blades across the central facade (as seen in drone_wm8/frame_020)
    for fu in range(-18, 20, 3):
        add_uv_box(bm, uc + fu, v_rec_front + 0.45, 0.25, 0.9, z_l4_top, z_l7_top + 0.4, mat_idx=0)

    # Rear (South) & Side (West & East) facades
    for fl in range(6):
        fz0 = z_g2 + fl * 3.7
        add_recessed_window_wall(bm, '-v', uc, v_min + 0.3, 4.8, 0.6, fz0, fz0 + 3.7, 11, 2.0, 1.9, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '-u', u_min + 0.3, v_main_c, 4.6, 0.6, fz0, fz0 + 3.7, 4, 2.0, 1.9, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '+u', u_max - 0.3, v_main_c, 4.6, 0.6, fz0, fz0 + 3.7, 4, 2.0, 1.9, 0.85, 0, 2, 1)

    # 6. Roof Parapets, Penthouse Towers, Rooftop Solar Array & "C" Plaque
    add_uv_box(bm, uc, v_main_c, su, d_main, z_l7_top, z_roof, mat_idx=0)
    for tu in (u_min + 5.5, u_max - 5.5):
        add_uv_box(bm, tu, v_main_c, 10.5, d_main - 2.0, z_roof, z_roof + 2.8, mat_idx=0)
    add_solar_array(bm, u_min + 12.0, u_max - 12.0, v_min + 2.5, v_main_max - 2.5, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=20, mat_pv=5, mat_steel=4, along_u=True)
    # "C" plaque on NW corner pier (tour_wk/f_023.jpg)
    add_uv_box(bm, u_min + 0.5, v_max + 0.05, 0.9, 0.08, z_g0 + 2.4, z_g0 + 3.3, mat_idx=8)

    # 7. West Outdoor Cafeteria Pergola Courtyard & Green Picnic Tables (tour_wk/f_023, f_024)
    courtyard_u = u_min - 4.2  # u ~ -76.4 (between Block B and Block C)
    add_uv_box(bm, courtyard_u, -64.0, 7.6, 36.0, z_plaza - 1.5, z_plaza + 0.05, mat_idx=6)
    # Tall white steel pergola portal frames
    for pv_p in range(-80, -44, 5):
        add_uv_box(bm, courtyard_u - 3.4, pv_p, 0.25, 0.25, z_plaza, z_g2, mat_idx=3)
        add_uv_box(bm, courtyard_u + 3.4, pv_p, 0.25, 0.25, z_plaza, z_g2, mat_idx=3)
        add_uv_box(bm, courtyard_u, pv_p, 7.1, 0.22, z_g2 - 0.25, z_g2, mat_idx=3)
    # Longitudinal pergola beams
    add_uv_box(bm, courtyard_u - 3.4, -62.0, 0.22, 36.0, z_g2 - 0.25, z_g2, mat_idx=3)
    add_uv_box(bm, courtyard_u + 3.4, -62.0, 0.22, 36.0, z_g2 - 0.25, z_g2, mat_idx=3)
    # Rows of green round picnic tables (2 columns x 7 rows)
    for row in range(7):
        tv = -78.0 + row * 4.8
        for tu_off in (-1.8, 1.8):
            add_uv_box(bm, courtyard_u + tu_off, tv, 1.4, 1.4, z_plaza + 0.72, z_plaza + 0.80, mat_idx=7)
            add_uv_box(bm, courtyard_u + tu_off, tv, 1.9, 1.9, z_plaza + 0.40, z_plaza + 0.46, mat_idx=7)
            add_uv_box(bm, courtyard_u + tu_off, tv, 0.25, 0.25, z_plaza, z_plaza + 0.72, mat_idx=7)

    return finalize_bmesh_object(
        bm, "Block_C_Computing", col, mat_list,
        confidence="Verified",
        sources=["GIS-01", "IMG-OFF-06", "VID-01", "VID-03", "VID-04"],
        notes="8-level 2019 Computing Tower with 10 diagonal V-struts, L2 terrace awning, West pergola patio"
    )


def build_block_d_and_skybridges(col, mats, terrain_plane):
    """Build Block D (2025 East Wing, ~62.5m x 27.7m replacing former Warehouse+Mosque)
    and 5-level enclosed skybridges to Block C."""
    mat_list = [
        mats["comp_white"],    # 0
        mats["glass_green"],   # 1
        mats["frame_dark"],    # 2
        mats["steel"],         # 3
        mats["solar_pv"],      # 4
        mats["paver_grey"],    # 5
        mats["glass_clear"],   # 6
    ]
    bm = bmesh.new()

    # Block D footprint: u=[-1.5, 61.0] (62.5m), v=[-82.7, -55.0] (27.7m)
    uc, vc = 29.75, -68.85
    su, sv = 62.5, 27.7
    u_min, u_max = uc - su * 0.5, uc + su * 0.5
    v_min, v_max = vc - sv * 0.5, vc + sv * 0.5

    z0 = terrain_z(*uv_to_xy(uc, v_max), terrain_plane) + 0.20

    # Vertical Story Datum (observed in campus-1.webp & campus-8.webp):
    # Basement clerestory + Double-height G/L1 vertical glazing (NO diagonal struts) +
    # L2 5-bay open loggia + L3 12-bay square window band + L4-L6 tall 3-story towers & curtain walls + L7 parapet
    z_base0 = z0 - 1.4
    z_base1 = z0 + 0.8
    z_g2 = z_base1 + 6.4     # Double-height Ground + L1
    z_l2_top = z_g2 + 3.4    # Level 2 open 5-bay loggia
    z_l3_top = z_l2_top + 3.6  # Level 3 12-window band + projecting ledge
    z_l6_top = z_l3_top + 12.2  # Levels 4, 5, 6 (3 tall upper floors)
    z_roof = z_l6_top + 0.9

    # 1. Basement Clerestory Plinth + East Vehicle Underpass (campus-8.webp bottom-left)
    add_uv_box(bm, uc, vc, su, sv, z_base0 - 1.2, z_base1, mat_idx=0)
    add_recessed_window_wall(bm, '+v', uc - 6.0, v_max - 0.25, 4.4, 0.5, z_base0, z_base1, 10, 1.8, 1.1, 0.5, 0, 2, 1)

    # 2. Ground + Level 1 Double-Height Vertical Slit Bays (NO diagonal struts!)
    add_uv_box(bm, uc, vc - 0.6, su - 1.2, sv - 1.4, z_base1, z_g2, mat_idx=0)
    # Flanking tower 4 vertical slits each
    tower_w = 12.2
    for tu in (u_min + tower_w * 0.5, u_max - tower_w * 0.5):
        add_recessed_window_wall(bm, '+v', tu, v_max - 0.25, 2.7, 0.6, z_base1, z_g2, 4, 1.1, 5.2, 0.5, 0, 2, 1)
    # Central 7 vertical slit/curtain bays
    add_recessed_window_wall(bm, '+v', uc, v_max - 0.25, 5.2, 0.6, z_base1, z_g2, 7, 2.2, 5.2, 0.5, 0, 2, 1)

    # 3. Level 2 — 5 Wide Horizontal Open Loggia Openings with Pipe Railings (campus-1.webp & campus-8.webp)
    add_uv_box(bm, uc, vc - 1.4, su - 1.4, sv - 3.0, z_g2, z_l2_top, mat_idx=0)
    # 5-bay central loggia piers + flanking tower slit windows
    for p_idx in range(6):
        pu = (u_min + tower_w) + p_idx * ((su - 2 * tower_w) / 5.0)
        add_uv_box(bm, pu, v_max - 0.35, 1.1, 0.7, z_g2, z_l2_top, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.35, su - 2 * tower_w, 0.08, z_g2 + 0.95, z_g2 + 1.05, mat_idx=3)
    add_uv_box(bm, uc, v_max - 1.8, su - 2 * tower_w, 0.15, z_g2 + 0.2, z_l2_top - 0.2, mat_idx=1)
    for tu in (u_min + tower_w * 0.5, u_max - tower_w * 0.5):
        add_recessed_window_wall(bm, '+v', tu, v_max - 0.25, 2.7, 0.6, z_g2, z_l2_top, 4, 1.1, 2.2, 0.6, 0, 2, 1)

    # 4. Level 3 — Continuous Window Band + Projecting Horizontal Cornice Ledge
    add_uv_box(bm, uc, vc - 0.4, su - 1.0, sv - 0.8, z_l2_top, z_l3_top, mat_idx=0)
    add_recessed_window_wall(bm, '+v', uc, v_max - 0.25, 4.4, 0.6, z_l2_top, z_l3_top, 9, 1.8, 1.75, 0.85, 0, 2, 1)
    for tu in (u_min + tower_w * 0.5, u_max - tower_w * 0.5):
        add_recessed_window_wall(bm, '+v', tu, v_max - 0.25, 2.7, 0.6, z_l2_top, z_l3_top, 4, 1.1, 2.4, 0.5, 0, 2, 1)
    # Balcony ledge above Level 3
    add_uv_box(bm, uc, v_max + 0.2, su + 0.6, 1.2, z_l3_top - 0.35, z_l3_top + 0.1, mat_idx=0)

    # 5. Levels 4, 5, 6 — Projecting Flanking Corner Towers (4 continuous tall vertical slits) + Central Twin 3x3 Curtain Walls
    v_tower_front = vc + 0.3 + (sv + 0.6) * 0.5  # -54.40 exact front face of tower
    for tu in (u_min + tower_w * 0.5, u_max - tower_w * 0.5):
        # Solid projecting tower volume
        add_uv_box(bm, tu, vc + 0.3, tower_w, sv + 0.6, z_l3_top, z_l6_top + 2.4, mat_idx=0)
        # 4 continuous vertical dark-glass slits proud of v_tower_front (-54.40) so clearly visible!
        for s_idx in range(4):
            su_slit = tu - 4.05 + s_idx * 2.7
            add_uv_box(bm, su_slit, v_tower_front + 0.04, 1.10, 0.16, z_l3_top + 0.5, z_l6_top + 0.6, mat_idx=1)
            add_uv_box(bm, su_slit, v_tower_front + 0.08, 1.24, 0.10, z_l3_top + 0.5, z_l3_top + 0.58, mat_idx=2)
            add_uv_box(bm, su_slit, v_tower_front + 0.08, 1.24, 0.10, z_l6_top + 0.52, z_l6_top + 0.6, mat_idx=2)

    # Recessed central wall between towers
    v_rec_front = v_max - 1.1
    add_uv_box(bm, uc, (v_min + v_rec_front) * 0.5, su - 2 * tower_w, v_rec_front - v_min, z_l3_top, z_l6_top, mat_idx=0)
    for fl in range(3):
        fz0 = z_l3_top + fl * 3.8
        add_recessed_window_wall(bm, '+v', uc, v_rec_front - 0.2, 2.9, 0.5, fz0, fz0 + 3.8, 3, 1.65, 2.1, 0.8, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc - 16.2, v_rec_front - 0.2, 2.7, 0.5, fz0, fz0 + 3.8, 2, 1.55, 2.1, 0.8, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc + 16.2, v_rec_front - 0.2, 2.7, 0.5, fz0, fz0 + 3.8, 2, 1.55, 2.1, 0.8, 0, 2, 1)
    _add_curtain_wall_3x3(bm, '+v', uc - 8.8, v_rec_front + 0.1, 8.4, z_l3_top + 0.2, z_l6_top - 0.2, 2, 1)
    _add_curtain_wall_3x3(bm, '+v', uc + 8.8, v_rec_front + 0.1, 8.4, z_l3_top + 0.2, z_l6_top - 0.2, 2, 1)
    for fu in range(-18, 20, 3):
        add_uv_box(bm, uc + fu, v_rec_front + 0.45, 0.25, 0.85, z_l3_top, z_l6_top + 0.3, mat_idx=0)

    # Rear & Side Walls + Newly Inaugurated Panoramic Glass Elevator Shaft (South/West visible bay)
    for fl in range(6):
        fz0 = z_base1 + fl * 3.9
        add_recessed_window_wall(bm, '-v', uc, v_min + 0.3, 4.8, 0.6, fz0, fz0 + 3.9, 11, 2.0, 1.9, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '+u', u_max - 0.3, vc, 4.6, 0.6, fz0, fz0 + 3.9, 4, 2.0, 1.9, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '-u', u_min + 0.3, vc, 4.6, 0.6, fz0, fz0 + 3.9, 4, 2.0, 1.9, 0.85, 0, 2, 1)
    # Panoramic Glass Elevator Shaft (Oct 2026 addition on West/South core)
    add_uv_box(bm, uc - 8.0, v_min - 1.1, 3.4, 2.2, z_base0, z_roof + 1.5, mat_idx=3)
    add_uv_box(bm, uc - 8.0, v_min - 1.15, 2.6, 2.1, z_base0 + 0.4, z_roof + 1.0, mat_idx=6)

    # 6. Roof & Solar Array
    add_uv_box(bm, uc, vc, su, sv, z_l6_top, z_roof, mat_idx=0)
    add_solar_array(bm, u_min + 13.0, u_max - 13.0, v_min + 2.5, v_max - 2.5, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=20, mat_pv=4, mat_steel=3, along_u=True)

    # 7. Five-Level Enclosed Skybridges spanning ~8.0m alley between Block C (u=-9.5) and Block D (u=-1.5)
    sb_u = -5.5
    sb_v = -68.5
    for lvl in range(5):
        sz0 = z_g2 + 0.4 + lvl * 3.85
        sz1 = sz0 + 3.0
        add_uv_box(bm, sb_u, sb_v, 8.2, 4.2, sz0, sz0 + 0.35, mat_idx=0)
        add_uv_box(bm, sb_u, sb_v, 8.2, 4.2, sz1 - 0.3, sz1, mat_idx=0)
        add_uv_box(bm, sb_u, sb_v + 1.95, 8.2, 0.14, sz0 + 0.35, sz1 - 0.3, mat_idx=1)
        add_uv_box(bm, sb_u, sb_v - 1.95, 8.2, 0.14, sz0 + 0.35, sz1 - 0.3, mat_idx=1)
        # Mullion ribs
        for mu in (-8.2, -5.5, -2.8):
            add_uv_box(bm, mu, sb_v, 0.16, 4.3, sz0 + 0.3, sz1 - 0.25, mat_idx=2)

    return finalize_bmesh_object(
        bm, "Block_D_Computing", col, mat_list,
        confidence="Estimated",
        sources=["IMG-OFF-01", "IMG-OFF-02", "VID-03", "VID-05", "User_Correction"],
        notes="2025 East Computing Wing (62.5x27.7m) replacing former Warehouse+Mosque, 5 skybridges, Oct 2026 panoramic elevator"
    )
