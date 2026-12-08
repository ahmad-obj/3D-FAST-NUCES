"""Phase 3 Detailed Exterior: Block B (FAST School of Engineering)."""
import math
import bmesh
from core.gis_loader import terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_cylinder_uv, add_turquoise_dome,
    add_recessed_window_wall, add_solar_array, add_oriented_strut,
    uv_point_3d, finalize_bmesh_object,
)


def add_helical_stair_tower(bm, cu, cv, z0, floor_hs, radius, mat_conc, mat_rail):
    """Build the iconic open circular spiral staircase in Block B's courtyard portico."""
    # Central column
    total_h = sum(floor_hs)
    add_cylinder_uv(bm, cu, cv, 0.55, z0, z0 + total_h + 0.5, segs=12, mat_idx=mat_conc)
    # Portico frame posts around the stair well
    r_p = radius + 0.65
    for su, sv in ((-r_p, -r_p), (r_p, -r_p), (r_p, r_p), (-r_p, r_p)):
        add_uv_box(bm, cu + su, cv + sv, 0.75, 0.75, z0, z0 + total_h + 0.6, mat_idx=mat_conc)
    add_uv_box(bm, cu, cv, r_p * 2 + 0.8, r_p * 2 + 0.8, z0 + total_h, z0 + total_h + 0.8, mat_idx=mat_conc)

    # Helical stair treads & curved balustrade
    n_steps = 44
    ang_start = -math.pi * 0.25
    ang_span = math.pi * 3.2
    prev_outer = None
    for i in range(n_steps):
        t = i / float(n_steps)
        a = ang_start + t * ang_span
        zz = z0 + t * (total_h - 0.6)
        # Step wedge box along radial angle
        r_mid = radius * 0.62
        pu = cu + r_mid * math.cos(a)
        pv = cv + r_mid * math.sin(a)
        add_uv_box(bm, pu, pv, 0.95, 0.45, zz, zz + 0.22, mat_idx=mat_conc)
        # Outer handrail post
        ou = cu + (radius - 0.15) * math.cos(a)
        ov = cv + (radius - 0.15) * math.sin(a)
        cur_outer = uv_point_3d(ou, ov, zz + 1.05)
        if prev_outer is not None:
            add_oriented_strut(bm, prev_outer, cur_outer, 0.08, 0.12, mat_idx=mat_rail)
        if i % 2 == 0:
            add_uv_box(bm, ou, ov, 0.06, 0.06, zz + 0.15, zz + 1.05, mat_idx=mat_rail)
        prev_outer = cur_outer


def build_block_b(col, mats, terrain_plane):
    """Build Block B (FSE) L-wing, courtyard colonnade, spiral stair tower, 2nd dome, and solar roof."""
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
    ]
    bm = bmesh.new()

    # Block B spans u=[-149.4, -79.0], v=[-87.0, -21.5] as L-wing:
    # West Arm: u=[-149.4, -121.8], v=[-87.0, -21.5] (27.6m x 65.5m)
    # South Arm: u=[-121.8, -79.0], v=[-87.0, -63.5] (42.8m x 23.5m)
    cx, cy = uv_to_xy(-122.0, -56.0)
    z0 = terrain_z(cx, cy, terrain_plane) + 0.35

    z_g0 = z0 + 0.6
    z_g1 = z_g0 + 3.8
    z_l1 = z_g1 + 3.6
    z_l2 = z_l1 + 3.8
    z_roof = z_l2 + 0.5

    # 1. Plinth & Base
    add_uv_box(bm, -135.6, -54.2, 28.0, 66.0, z0 - 2.2, z_g0, mat_idx=0)
    add_uv_box(bm, -100.4, -75.2, 43.2, 24.0, z0 - 2.2, z_g0, mat_idx=0)

    # 2. West Arm Core + East Courtyard Facade (facing EE Lawn at u=-121.8)
    add_uv_box(bm, -136.0, -54.2, 26.4, 64.0, z_g0, z_l2, mat_idx=0)
    add_recessed_window_wall(bm, '+u', -122.1, -39.5, 4.6, 0.7, z_g0, z_g1, 6, 2.8, 2.6, 0.3, 0, 4, 3)
    add_recessed_window_wall(bm, '+u', -122.1, -39.5, 4.6, 0.7, z_g1, z_l1, 6, 2.4, 2.1, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+u', -122.1, -39.5, 4.6, 0.7, z_l1, z_l2, 6, 2.4, 2.0, 0.85, 0, 4, 3)
    # West Arm Outer (-u) rear facade
    add_recessed_window_wall(bm, '-u', -149.1, -54.2, 5.0, 0.6, z_g0, z_g1, 11, 2.2, 1.8, 0.9, 0, 4, 3)
    add_recessed_window_wall(bm, '-u', -149.1, -54.2, 5.0, 0.6, z_g1, z_l1, 11, 2.2, 1.8, 0.85, 0, 4, 3)
    add_recessed_window_wall(bm, '-u', -149.1, -54.2, 5.0, 0.6, z_l1, z_l2, 11, 2.2, 1.8, 0.85, 0, 4, 3)

    # 3. South Arm Core + North Courtyard Facade (facing EE Lawn at v=-63.5)
    add_uv_box(bm, -100.4, -75.5, 42.0, 22.8, z_g0, z_l2, mat_idx=0)
    add_recessed_window_wall(bm, '+v', -97.5, -63.8, 4.6, 0.7, z_g0, z_g1, 7, 2.8, 2.6, 0.3, 0, 4, 3)
    add_recessed_window_wall(bm, '+v', -97.5, -63.8, 4.6, 0.7, z_g1, z_l1, 7, 2.4, 2.1, 0.85, 0, 4, 3, True, 2)
    add_recessed_window_wall(bm, '+v', -97.5, -63.8, 4.6, 0.7, z_l1, z_l2, 7, 2.4, 2.0, 0.85, 0, 4, 3)
    # South Arm Outer (-v) & East (+u) facades
    add_recessed_window_wall(bm, '-v', -114.0, -86.7, 5.2, 0.6, z_g0, z_g1, 12, 2.2, 1.8, 0.9, 0, 4, 3)
    add_recessed_window_wall(bm, '-v', -114.0, -86.7, 5.2, 0.6, z_g1, z_l1, 12, 2.2, 1.8, 0.85, 0, 4, 3)
    add_recessed_window_wall(bm, '-v', -114.0, -86.7, 5.2, 0.6, z_l1, z_l2, 12, 2.2, 1.8, 0.85, 0, 4, 3)
    add_recessed_window_wall(bm, '+u', -79.3, -75.2, 4.6, 0.6, z_g0, z_g1, 4, 2.2, 1.8, 0.9, 0, 4, 3)
    add_recessed_window_wall(bm, '+u', -79.3, -75.2, 4.6, 0.6, z_g1, z_l1, 4, 2.2, 1.8, 0.85, 0, 4, 3)
    add_recessed_window_wall(bm, '+u', -79.3, -75.2, 4.6, 0.6, z_l1, z_l2, 4, 2.2, 1.8, 0.85, 0, 4, 3)

    # 4. Iconic "B" Peach-Brick Courtyard Portal (on North face of South Arm at u=-110.5, v=-63.5 facing +v)
    add_uv_box(bm, -115.2, -62.9, 2.2, 1.6, z_g0, z_l2 + 0.4, mat_idx=1)
    add_uv_box(bm, -105.8, -62.9, 2.2, 1.6, z_g0, z_l2 + 0.4, mat_idx=1)
    add_uv_box(bm, -110.5, -62.9, 11.6, 1.6, z_l2 - 1.3, z_l2 + 0.4, mat_idx=1)
    # Teal mosaic HOLLOW arch frame (left, right, top) + dark glass doorway inside
    add_uv_box(bm, -112.9, -62.9, 0.65, 0.7, z_g0, z_l1 + 1.6, mat_idx=2)
    add_uv_box(bm, -108.1, -62.9, 0.65, 0.7, z_g0, z_l1 + 1.6, mat_idx=2)
    add_uv_box(bm, -110.5, -62.9, 5.45, 0.7, z_l1 + 1.0, z_l1 + 1.6, mat_idx=2)
    add_uv_box(bm, -110.5, -63.25, 4.2, 0.2, z_g0, z_l1 + 1.0, mat_idx=3)
    # "B" white plaque
    add_uv_box(bm, -115.2, -62.08, 0.85, 0.08, z_g0 + 1.8, z_g0 + 2.65, mat_idx=8)
    # Tall cylindrical columns with teal collars
    for cu_col, cv_col in ((-116.8, -62.8), (-104.2, -62.8), (-121.2, -46.0), (-121.2, -26.0)):
        add_cylinder_uv(bm, cu_col, cv_col, 0.46, z_g0, z_l2, segs=12, mat_idx=0)
        add_cylinder_uv(bm, cu_col, cv_col, 0.52, z_l2 - 0.4, z_l2 - 0.1, segs=12, mat_idx=2)

    # 5. Open Circular Spiral Staircase Tower (West Arm corner to the right of B portal at u=-120.5, v=-56.0)
    add_helical_stair_tower(bm, -120.5, -56.0, z_g0, [3.8, 3.6, 3.8], radius=3.0, mat_conc=0, mat_rail=9)

    # 6. Green-Roofed Covered Pedestrian Link between Block A & Block B (u=-120.5, v=-21.5)
    add_uv_box(bm, -120.0, -21.2, 4.2, 11.0, z_g0 + 3.1, z_g0 + 3.4, mat_idx=7)
    for pv_l in (-25.5, -21.2, -17.0):
        add_cylinder_uv(bm, -118.4, pv_l, 0.14, z_g0, z_g0 + 3.1, segs=8, mat_idx=6)

    # 7. Roof Cornice, Parapets, 2nd Turquoise Dome & Solar Arrays
    add_uv_box(bm, -135.6, -54.2, 28.8, 66.8, z_l2 - 0.1, z_roof, mat_idx=0)
    add_uv_box(bm, -100.4, -75.2, 44.0, 24.8, z_l2 - 0.1, z_roof, mat_idx=0)

    # 2nd Turquoise Dome above Block B portal (u=-110.5, v=-75.0)
    add_turquoise_dome(bm, -110.5, -75.0, z_roof, radius=3.3, drum_h=3.0, mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=2)

    # Tilted solar arrays on West Arm & South Arm roofs
    add_solar_array(bm, -147.0, -124.0, -58.0, -24.0, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)
    add_solar_array(bm, -120.0, -82.0, -84.0, -66.5, z_roof, row_spacing=2.6, panel_depth=1.8, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=False)

    return finalize_bmesh_object(
        bm, "Block_B_FSE", col, mat_list,
        confidence="Verified",
        sources=["GIS-01", "IMG-OFF-05", "VID-01", "VID-02", "VID-03", "VID-04"],
        notes="L-wing, courtyard arcade, B portal, open helical stair tower, 2nd dome, solar arrays"
    )
