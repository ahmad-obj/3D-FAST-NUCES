"""Phase 3 Detailed Exterior: Block A (FAST School of Management)."""
import bmesh
from core.gis_loader import terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_cylinder_uv, add_turquoise_dome,
    add_recessed_window_wall, add_solar_array, finalize_bmesh_object,
)


def build_block_a(col, mats, terrain_plane):
    """Build Block A (FSM) with 15-bay East courtyard facade, peach/teal portal, dome, and solar roof."""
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

    uc, vc = -136.45, 18.10
    su, sv = 31.5, 75.4
    u_min, u_max = uc - su * 0.5, uc + su * 0.5  # -152.2 .. -120.7
    v_min, v_max = vc - sv * 0.5, vc + sv * 0.5  # -19.6 .. +55.8

    cx, cy = uv_to_xy(uc, vc)
    z0 = terrain_z(cx, cy, terrain_plane) + 0.35

    # 1. Ground Plinth & Entrance Steps (leave inner lobby/auditorium bay clear above z0+0.9)
    add_uv_box(bm, uc, vc, su + 0.8, sv + 0.8, z0 - 2.2, z0 + 0.9, mat_idx=0)
    # East courtyard entrance apron + 5 steps
    for s in range(5):
        step_u = u_max + 0.6 + s * 0.55
        add_uv_box(bm, step_u, vc, 0.65, 11.0, z0 - 0.5, z0 + 0.85 - s * 0.17, mat_idx=9)
    # North parking entrance apron + steps
    for s in range(5):
        step_v = v_max + 0.6 + s * 0.55
        add_uv_box(bm, uc, step_v, 11.0, 0.65, z0 - 0.5, z0 + 0.85 - s * 0.17, mat_idx=9)

    # 2. Inner Core Structural Shell (hollowed at Lobby v=[10,26] and Auditorium v=[-17,5] on G/L1)
    z_g0 = z0 + 0.9
    z_g1 = z_g0 + 3.8   # Ground arcade
    z_l1 = z_g1 + 3.5   # Level 1
    z_l2 = z_l1 + 3.5   # Level 2
    z_l3 = z_l2 + 3.9   # Level 3 + cornice
    # Solid core ONLY in North wing (v=[26, 55]) and upper floors (z_l1..z_l3) so Lobby & Auditorium are open inside!
    add_uv_box(bm, uc - 0.3, 40.5, su - 1.4, 29.0, z_g0, z_l1, mat_idx=0)
    add_uv_box(bm, uc - 0.3, 7.5, su - 1.4, 5.0, z_g0, z_l1, mat_idx=0)
    add_uv_box(bm, uc - 0.3, vc, su - 1.4, sv - 1.4, z_l1, z_l3, mat_idx=0)
    # Perimeter backing walls around South/West Auditorium & Lobby (outside interior room bounds)
    add_uv_box(bm, u_min + 1.2, 2.0, 1.8, 38.0, z_g0, z_l1, mat_idx=0)
    add_uv_box(bm, uc - 0.3, v_min + 1.2, su - 1.4, 1.8, z_g0, z_l1, mat_idx=0)

    # 3. East Courtyard Facade (+u face at u_max) — 5 bays North, Central Pavilion, 5 bays South
    bay_len = 4.9
    # South wing bays (5 bays: v = -18.5 .. +6.0)
    v_south_c = -6.25
    # Ground arcade piers + recessed glass
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_south_c, bay_len, 0.7, z_g0, z_g1, 5, 3.0, 2.7, 0.25, 0, 4, 3)
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_south_c, bay_len, 0.7, z_g1, z_l1, 5, 2.3, 1.85, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_south_c, bay_len, 0.7, z_l1, z_l2, 5, 2.3, 1.85, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_south_c, bay_len, 0.7, z_l2, z_l3 - 0.4, 5, 2.5, 2.0, 0.80, 0, 4, 3)

    # North wing bays (5 bays: v = +30.2 .. +54.7)
    v_north_c = 42.45
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_north_c, bay_len, 0.7, z_g0, z_g1, 5, 3.0, 2.7, 0.25, 0, 4, 3)
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_north_c, bay_len, 0.7, z_g1, z_l1, 5, 2.3, 1.85, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_north_c, bay_len, 0.7, z_l1, z_l2, 5, 2.3, 1.85, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+u', u_max - 0.35, v_north_c, bay_len, 0.7, z_l2, z_l3 - 0.4, 5, 2.5, 2.0, 0.80, 0, 4, 3)

    # Central Pavilion flanking the Portal (v = +6.0 .. +30.2 -> 2 bays each side + central portal)
    for pv in (8.6, 27.6):
        add_recessed_window_wall(bm, '+u', u_max - 0.20, pv, 4.4, 0.8, z_g0, z_g1, 1, 2.2, 2.5, 0.4, 0, 4, 3)
        add_recessed_window_wall(bm, '+u', u_max - 0.20, pv, 4.4, 0.8, z_g1, z_l1, 1, 2.1, 1.8, 0.85, 0, 4, 3, True, 2)
        add_recessed_window_wall(bm, '+u', u_max - 0.20, pv, 4.4, 0.8, z_l1, z_l2, 1, 2.1, 1.8, 0.85, 0, 4, 3, True, 2)
    # Level 3 continuous 5-bay central crown across v = +6.5 .. +29.7
    add_recessed_window_wall(bm, '+u', u_max - 0.15, vc, 4.6, 0.9, z_l2, z_l3 - 0.4, 5, 2.6, 2.05, 0.80, 0, 4, 3)

    # 4. Central East Peach-Brick Portal + Teal Mosaic Arch + Twin Cupolas + Tall Columns
    p_u = u_max + 0.45
    # Peach brick outer portal piers & lintel
    add_uv_box(bm, p_u, vc - 4.7, 1.4, 2.4, z_g0, z_l2 + 0.5, mat_idx=1)
    add_uv_box(bm, p_u, vc + 4.7, 1.4, 2.4, z_g0, z_l2 + 0.5, mat_idx=1)
    add_uv_box(bm, p_u, vc, 1.4, 11.8, z_l2 - 1.2, z_l2 + 0.5, mat_idx=1)
    # Teal tile bands on peach portal
    add_uv_box(bm, p_u + 0.72, vc - 4.7, 0.04, 2.42, z_g1 + 1.5, z_g1 + 1.75, mat_idx=2)
    add_uv_box(bm, p_u + 0.72, vc + 4.7, 0.04, 2.42, z_g1 + 1.5, z_g1 + 1.75, mat_idx=2)
    add_uv_box(bm, p_u + 0.72, vc - 4.7, 0.04, 2.42, z_l1 + 1.5, z_l1 + 1.75, mat_idx=2)
    add_uv_box(bm, p_u + 0.72, vc + 4.7, 0.04, 2.42, z_l1 + 1.5, z_l1 + 1.75, mat_idx=2)
    # Recessed teal mosaic arch border + dark glass entrance doors
    add_uv_box(bm, p_u - 0.2, vc - 2.6, 0.6, 0.55, z_g0, z_l1 + 1.8, mat_idx=2)
    add_uv_box(bm, p_u - 0.2, vc + 2.6, 0.6, 0.55, z_g0, z_l1 + 1.8, mat_idx=2)
    add_uv_box(bm, p_u - 0.2, vc, 0.6, 5.75, z_l1 + 1.3, z_l1 + 1.85, mat_idx=2)
    add_uv_box(bm, p_u - 0.45, vc, 0.15, 4.6, z_g0, z_l1 + 1.3, mat_idx=3)
    # Transom clerestory mullions
    add_uv_box(bm, p_u - 0.35, vc, 0.12, 7.0, z_l1 + 2.8, z_l2 - 1.2, mat_idx=3)
    # Twin mini flanking turquoise cupolas + white "A" plaque
    for side in (-1, 1):
        cu_p, cv_p = p_u - 0.1, vc + side * 6.0
        add_cylinder_uv(bm, cu_p, cv_p, 0.75, z_g0, z_l2 + 0.2, segs=12, mat_idx=0)
        add_cylinder_uv(bm, cu_p, cv_p, 0.68, z_l2 + 0.2, z_l2 + 1.0, segs=10, mat_idx=2)
    # "A" plaque on South side of portal
    add_uv_box(bm, p_u + 0.72, vc - 5.2, 0.05, 0.9, z_g0 + 1.8, z_g0 + 2.7, mat_idx=8)

    # Full-height cylindrical cream columns flanking central pavilion (v = 4.2, 11.4, 24.8, 32.0)
    for col_v in (4.0, 11.2, 25.0, 32.2):
        add_cylinder_uv(bm, u_max + 0.65, col_v, 0.48, z_g0, z_l2, segs=12, mat_idx=0)
        add_cylinder_uv(bm, u_max + 0.65, col_v, 0.54, z_l2 - 0.4, z_l2 - 0.1, segs=12, mat_idx=2)

    # 5. Corner Dark-Glass Bays (NE & SE corners)
    for corner_v in (v_max - 2.8, v_min + 2.8):
        add_uv_box(bm, u_max - 0.1, corner_v, 1.1, 4.6, z_g1, z_l2 + 0.2, mat_idx=4)
        add_uv_box(bm, u_max + 0.02, corner_v, 0.9, 4.2, z_g1 + 0.15, z_l2 + 0.05, mat_idx=3)

    # 6. North Facade (+v face at v_max) with Peach Portal + Flanking Windows (seen in drone_wm8/frame_002)
    add_recessed_window_wall(bm, '+v', u_min + 6.5, v_max - 0.3, 4.8, 0.6, z_g0, z_g1, 2, 2.4, 2.2, 0.6, 0, 4, 3)
    add_recessed_window_wall(bm, '+v', u_min + 6.5, v_max - 0.3, 4.8, 0.6, z_g1, z_l1, 2, 2.2, 1.8, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+v', u_min + 6.5, v_max - 0.3, 4.8, 0.6, z_l1, z_l2, 2, 2.2, 1.8, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+v', u_min + 6.5, v_max - 0.3, 4.8, 0.6, z_l2, z_l3 - 0.4, 2, 2.4, 2.0, 0.8, 0, 4, 3)
    add_recessed_window_wall(bm, '+v', u_max - 6.5, v_max - 0.3, 4.8, 0.6, z_g0, z_g1, 2, 2.4, 2.2, 0.6, 0, 4, 3)
    add_recessed_window_wall(bm, '+v', u_max - 6.5, v_max - 0.3, 4.8, 0.6, z_g1, z_l1, 2, 2.2, 1.8, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+v', u_max - 6.5, v_max - 0.3, 4.8, 0.6, z_l1, z_l2, 2, 2.2, 1.8, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+v', u_max - 6.5, v_max - 0.3, 4.8, 0.6, z_l2, z_l3 - 0.4, 2, 2.4, 2.0, 0.8, 0, 4, 3)
    # North Peach Portal
    add_uv_box(bm, uc - 4.2, v_max + 0.4, 2.2, 1.3, z_g0, z_l2 + 0.4, mat_idx=1)
    add_uv_box(bm, uc + 4.2, v_max + 0.4, 2.2, 1.3, z_g0, z_l2 + 0.4, mat_idx=1)
    add_uv_box(bm, uc, v_max + 0.4, 10.6, 1.3, z_l2 - 1.1, z_l2 + 0.4, mat_idx=1)
    add_uv_box(bm, uc, v_max - 0.1, 5.2, 0.2, z_g0, z_l1 + 1.2, mat_idx=3)
    add_uv_box(bm, uc, v_max, 5.8, 0.35, z_l1 + 1.0, z_l1 + 1.5, mat_idx=2)

    # 7. West Rear Facade (-u face at u_min)
    add_recessed_window_wall(bm, '-u', u_min + 0.3, vc, 5.2, 0.6, z_g0, z_g1, 13, 2.2, 1.8, 0.9, 0, 4, 3)
    add_recessed_window_wall(bm, '-u', u_min + 0.3, vc, 5.2, 0.6, z_g1, z_l1, 13, 2.2, 1.8, 0.85, 0, 4, 3)
    add_recessed_window_wall(bm, '-u', u_min + 0.3, vc, 5.2, 0.6, z_l1, z_l2, 13, 2.2, 1.8, 0.85, 0, 4, 3)
    add_recessed_window_wall(bm, '-u', u_min + 0.3, vc, 5.2, 0.6, z_l2, z_l3 - 0.4, 13, 2.4, 2.0, 0.8, 0, 4, 3)

    # 8. Deep Roof Cornice & Parapet + Central Turquoise Dome + Rooftop Solar & Water Tanks
    add_uv_box(bm, uc, vc, su + 1.4, sv + 1.4, z_l3 - 0.45, z_l3 + 0.15, mat_idx=0)
    # Parapet wall around roof edge
    p_h = 0.9
    add_uv_box(bm, u_max + 0.1, vc, 0.45, sv + 0.6, z_l3 + 0.15, z_l3 + 0.15 + p_h, mat_idx=0)
    add_uv_box(bm, u_min - 0.1, vc, 0.45, sv + 0.6, z_l3 + 0.15, z_l3 + 0.15 + p_h, mat_idx=0)
    add_uv_box(bm, uc, v_max + 0.1, su + 0.6, 0.45, z_l3 + 0.15, z_l3 + 0.15 + p_h, mat_idx=0)
    add_uv_box(bm, uc, v_min - 0.1, su + 0.6, 0.45, z_l3 + 0.15, z_l3 + 0.15 + p_h, mat_idx=0)

    z_roof = z_l3 + 0.15
    # Central 12-sided Drum + Turquoise Ribbed Dome
    add_turquoise_dome(bm, uc + 1.5, vc, z_roof, radius=4.6, drum_h=3.6, mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=2)

    # Solar arrays covering North & South roof sections (as seen in drone_wm8/frame_018)
    add_solar_array(bm, u_min + 3.0, u_max - 3.0, v_min + 3.0, vc - 7.5, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)
    add_solar_array(bm, u_min + 3.0, u_max - 3.0, vc + 7.5, v_max - 3.0, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)

    # Blue cylindrical rooftop water tanks
    for tv in (vc - 10.0, vc - 12.2):
        add_cylinder_uv(bm, u_max - 4.0, tv, 0.9, z_roof, z_roof + 2.0, segs=12, mat_idx=7)

    return finalize_bmesh_object(
        bm, "Block_A_FSM", col, mat_list,
        confidence="Verified",
        sources=["GIS-01", "IMG-OFF-03", "IMG-OFF-04", "VID-01", "VID-04"],
        notes="15-bay East facade, peach/teal portal, 12-sided drum & ribbed dome, solar roof"
    )
