"""Phase 3 Detailed Exterior: Relocated FAST Mosque, Gates, Solar Carports, Gazebos & Sports Courts."""
import math
import bmesh
from core.gis_loader import terrain_z, uv_to_xy, xy_to_uv
from core.arch_primitives import (
    add_uv_box, add_cylinder_uv, add_oriented_strut, uv_point_3d, finalize_bmesh_object,
)


def build_relocated_mosque(col, mats, terrain_plane):
    """Build relocated FAST Mosque north of Basketball/Tennis courts toward A.K. Brohi Road
    (based on tour_wk_end/e_021.jpg, e_022.jpg & user verification)."""
    mat_list = [
        mats["sandstone"],   # 0 cream/white masonry walls
        mats["roof_grey"],   # 1 sloped metal/grey roof
        mats["glass_green"], # 2 windows
        mats["frame_dark"],  # 3 frames
        mats["paver_grey"],  # 4 plinth/porch
        mats["turf_green"],  # 5 entrance trim
    ]
    bm = bmesh.new()

    # Located at u=[12, 44] (32m wide), v=[58, 84] (26m deep) directly North of Basketball/Tennis courts
    uc, vc = 28.0, 71.0
    su, sv = 30.0, 22.0
    z0 = terrain_z(*uv_to_xy(uc, vc), terrain_plane) + 0.15

    # Stepped plinth & South entrance porch
    add_uv_box(bm, uc, vc, su + 1.6, sv + 2.4, z0 - 0.8, z0 + 0.45, mat_idx=4)
    # Main rectangular prayer hall (e_021.jpg: wide hall with cream/white end parapets)
    z_w0 = z0 + 0.45
    z_w1 = z_w0 + 4.8
    add_uv_box(bm, uc, vc, su, sv, z_w0, z_w1, mat_idx=0)
    # Side & end stepped parapet walls (visible white gable-top edge walls in e_021.jpg)
    add_uv_box(bm, uc - su * 0.5 + 0.25, vc, 0.5, sv + 0.4, z_w1, z_w1 + 0.95, mat_idx=0)
    add_uv_box(bm, uc + su * 0.5 - 0.25, vc, 0.5, sv + 0.4, z_w1, z_w1 + 0.95, mat_idx=0)
    # Sloped/gabled grey metal roof spanning above prayer hall
    ridge_z = z_w1 + 1.55
    p_sw = uv_point_3d(uc - su * 0.5 - 0.2, vc - sv * 0.5 - 0.3, z_w1 - 0.05)
    p_se = uv_point_3d(uc + su * 0.5 + 0.2, vc - sv * 0.5 - 0.3, z_w1 - 0.05)
    p_nw = uv_point_3d(uc - su * 0.5 - 0.2, vc + sv * 0.5 + 0.3, z_w1 - 0.05)
    p_ne = uv_point_3d(uc + su * 0.5 + 0.2, vc + sv * 0.5 + 0.3, z_w1 - 0.05)
    p_rw = uv_point_3d(uc - su * 0.5 - 0.2, vc, ridge_z)
    p_re = uv_point_3d(uc + su * 0.5 + 0.2, vc, ridge_z)
    for quad in ((p_sw, p_se, p_re, p_rw), (p_rw, p_re, p_ne, p_nw)):
        f = bm.faces.new([bm.verts.new(p) for p in quad])
        f.material_index = 1
    # Lower South entrance awning porch (facing courts)
    add_uv_box(bm, uc, vc - sv * 0.5 - 1.5, su - 2.0, 3.0, z_w0 + 2.8, z_w0 + 3.2, mat_idx=1)
    for pu in range(int(uc - su * 0.5 + 2), int(uc + su * 0.5), 4):
        add_uv_box(bm, pu, vc - sv * 0.5 - 2.7, 0.28, 0.28, z_w0, z_w0 + 2.8, mat_idx=0)
    # East ablution/annex wing (visible on right of e_021.jpg with warm lit windows)
    add_uv_box(bm, uc + su * 0.5 + 3.8, vc - 1.5, 6.8, 12.0, z_w0, z_w0 + 3.6, mat_idx=0)
    for wv in (-4.5, -1.5, 1.5):
        add_uv_box(bm, uc + su * 0.5 + 3.8, vc + wv - 1.5, 6.95, 1.6, z_w0 + 1.4, z_w0 + 2.6, mat_idx=2)
    # South & North rectangular window bays on main hall
    for wu in range(int(uc - 12), int(uc + 14), 4):
        add_uv_box(bm, wu, vc - sv * 0.5 - 0.05, 1.8, 0.12, z_w0 + 1.1, z_w0 + 3.1, mat_idx=2)
        add_uv_box(bm, wu, vc + sv * 0.5 + 0.05, 1.8, 0.12, z_w0 + 1.1, z_w0 + 3.1, mat_idx=2)

    return finalize_bmesh_object(
        bm, "FAST_Mosque_Relocated", col, mat_list,
        confidence="Estimated",
        sources=["VID-03 (e_021, e_022)", "User_Correction"],
        notes="Relocated north of Basketball & Tennis courts toward A.K. Brohi Road"
    )


def build_gates_carports_and_gazebos(col, mats, terrain_plane):
    """Build Main Gatehouse + Signboard, East Gatehouse, 3 Solar Carports, and 3 Octagonal Gazebos."""
    mat_list = [
        mats["comp_white"],   # 0
        mats["turf_green"],   # 1 green hipped roofs
        mats["solar_pv"],     # 2 carport top PV
        mats["carport_teal"], # 3 carport underside teal
        mats["steel"],        # 4 steel posts
        mats["chair_red"],    # 5 barrier arm red
        mats["plaque_white"], # 6 signboard
        mats["paver_grey"],   # 7 base curbs
        mats["glass_green"],  # 8 guardhouse glass
    ]
    bm = bmesh.new()

    # 1. Main Gatehouse (u=-82.5, v=92.5), Barrier Arms, and FAST-NUCES Signboard (tour_wk/f_001, f_002)
    mg_z = terrain_z(*uv_to_xy(-82.5, 92.5), terrain_plane)
    add_uv_box(bm, -85.5, 92.5, 3.6, 3.6, mg_z - 0.3, mg_z + 2.7, mat_idx=0)
    add_uv_box(bm, -85.5, 92.5, 3.7, 2.2, mg_z + 1.1, mg_z + 2.2, mat_idx=8)
    # Green pyramidal/hipped gatehouse roof
    p_top = uv_point_3d(-85.5, 92.5, mg_z + 4.1)
    corners = [uv_point_3d(-87.7, 90.3, mg_z + 2.7), uv_point_3d(-83.3, 90.3, mg_z + 2.7),
               uv_point_3d(-83.3, 94.7, mg_z + 2.7), uv_point_3d(-87.7, 94.7, mg_z + 2.7)]
    vt = bm.verts.new(p_top)
    vc_g = [bm.verts.new(p) for p in corners]
    for k in range(4):
        f = bm.faces.new([vc_g[k], vc_g[(k+1)%4], vt])
        f.material_index = 1
    # Red-and-white barrier arms across Main Gate driveway
    for bv in (91.5, 94.0):
        add_uv_box(bm, -80.5, bv, 4.6, 0.14, mg_z + 0.95, mg_z + 1.12, mat_idx=5)
    # FAST-NUCES Main Entrance Signboard (west of gate)
    add_uv_box(bm, -91.5, 91.5, 5.2, 0.35, mg_z + 0.5, mg_z + 2.6, mat_idx=6)

    # 2. East Gatehouse (SE corner of Cricket Ground / NE corner of East Parking: u=156, v=-42)
    eg_z = terrain_z(*uv_to_xy(156.0, -42.0), terrain_plane)
    add_uv_box(bm, 156.0, -42.0, 8.0, 6.5, eg_z - 0.5, eg_z + 5.8, mat_idx=0)
    add_uv_box(bm, 156.0, -42.0, 8.2, 2.4, eg_z + 1.2, eg_z + 2.4, mat_idx=8)

    # 3. Three Solar Carport Canopies in North Parking (drone_wm8/frame_001, frame_002)
    for cu_c, cv_c, w_c in ((-48.0, 63.0, 56.0), (-50.0, 54.0, 52.0), (-52.0, 45.0, 48.0)):
        cz = terrain_z(*uv_to_xy(cu_c, cv_c), terrain_plane)
        # Teal underside + dark PV top
        add_uv_box(bm, cu_c, cv_c, w_c, 5.4, cz + 2.75, cz + 2.95, mat_idx=3)
        add_uv_box(bm, cu_c, cv_c, w_c, 5.4, cz + 2.95, cz + 3.08, mat_idx=2)
        # Steel support posts every 6m
        n_posts = int(w_c / 6.0)
        for p in range(n_posts + 1):
            pu = cu_c - w_c * 0.48 + (w_c * 0.96) * p / max(1, n_posts)
            add_uv_box(bm, pu, cv_c, 0.16, 0.16, cz - 0.2, cz + 2.75, mat_idx=4)

    # 4. Bus Shelter Shed West of Basketball Court (campus-6.webp: u=4, v=34)
    bs_z = terrain_z(*uv_to_xy(4.0, 34.0), terrain_plane)
    add_uv_box(bm, 4.0, 34.0, 4.2, 13.5, bs_z + 2.6, bs_z + 2.8, mat_idx=7)
    for sv_p in (28.0, 34.0, 40.0):
        add_uv_box(bm, 2.2, sv_p, 0.15, 0.15, bs_z, bs_z + 2.6, mat_idx=4)
        add_uv_box(bm, 5.8, sv_p, 0.15, 0.15, bs_z, bs_z + 2.6, mat_idx=4)

    # 5. Three Octagonal Green-Roofed Gazebos
    for gu, gv in ((-6.0, -45.0), (14.0, -34.0), (0.0, 74.0)):
        gx, gy = uv_to_xy(gu, gv)
        gz = terrain_z(gx, gy, terrain_plane)
        add_cylinder_uv(bm, gu, gv, 3.0, gz - 0.1, gz + 0.18, segs=8, mat_idx=7)
        for k in range(8):
            a = 2.0 * math.pi * k / 8.0
            add_uv_box(bm, gu + 2.6 * math.cos(a), gv + 2.6 * math.sin(a), 0.12, 0.12, gz + 0.18, gz + 2.45, mat_idx=4)
        # Conical octagonal green roof
        apex = uv_point_3d(gu, gv, gz + 3.85)
        va = bm.verts.new(apex)
        ring = [bm.verts.new(uv_point_3d(gu + 3.2 * math.cos(2*math.pi*k/8), gv + 3.2 * math.sin(2*math.pi*k/8), gz + 2.45)) for k in range(8)]
        for k in range(8):
            f = bm.faces.new([ring[k], ring[(k+1)%8], va])
            f.material_index = 1

    return finalize_bmesh_object(
        bm, "Site_Gates_Carports_Gazebos", col, mat_list,
        confidence="Estimated",
        sources=["VID-01", "VID-02", "VID-03", "IMG-OFF-07"]
    )


def build_sports_courts_and_fountain(col, mats, terrain_plane, osm_features):
    """Build detailed Basketball/Tennis/Futsal/Cricket markings, hoops, fences, floodlights,
    and FSM square-chamfered blue-tiled Fountain Plaza."""
    mat_list = [
        mats["paver_grey"],     # 0 court grey / stone plaza
        mats["court_blue"],     # 1 basketball keys
        mats["court_pink"],     # 2 basketball lane
        mats["court_yellow"],   # 3 center circle
        mats["white_line"],     # 4 court lines
        mats["turf_green"],     # 5 futsal turf / cricket pitch
        mats["steel"],          # 6 fence poles / floodlights
        mats["carport_teal"],   # 7 futsal blue dugouts
        mats["water_fountain"], # 8 fountain water
        mats["red_brick"],      # 9 fountain curb / brick border
        mats["sandstone"],      # 10 3-tier fountain stone
        mats["turquoise_tile"], # 11 fountain inner pool tile
    ]
    bm = bmesh.new()

    # 1. Basketball Court (u=[12.4, 29.3], v=[17.2, 48.8] -> center u=20.85, v=33.0, 15.5m x 28.5m)
    bb_u, bb_v = 20.85, 33.0
    bb_z = max(
        terrain_z(*uv_to_xy(12.4, 17.2), terrain_plane),
        terrain_z(*uv_to_xy(46.0, 17.2), terrain_plane),
        terrain_z(*uv_to_xy(12.4, 48.8), terrain_plane),
        terrain_z(*uv_to_xy(46.0, 48.8), terrain_plane),
    ) + 0.08
    add_uv_box(bm, bb_u, bb_v, 16.0, 29.0, bb_z - 0.8, bb_z, mat_idx=0)
    # White boundary lines
    add_uv_box(bm, bb_u, bb_v, 15.2, 0.12, bb_z, bb_z + 0.02, mat_idx=4)
    # Center yellow circle + painted blue semicircular keys & pink lanes (campus-6.webp)
    add_cylinder_uv(bm, bb_u, bb_v, 1.8, bb_z, bb_z + 0.025, segs=20, mat_idx=3)
    for sign in (-1, 1):
        kv = bb_v + sign * 11.2
        add_cylinder_uv(bm, bb_u, kv, 5.8, bb_z, bb_z + 0.02, segs=20, mat_idx=1)
        add_uv_box(bm, bb_u, bb_v + sign * 11.8, 4.6, 5.4, bb_z, bb_z + 0.025, mat_idx=2)
        # Hoop pole & backboard
        hv = bb_v + sign * 14.3
        add_uv_box(bm, bb_u, hv, 0.22, 0.22, bb_z, bb_z + 3.4, mat_idx=6)
        add_uv_box(bm, bb_u, hv - sign * 0.8, 0.15, 1.4, bb_z + 3.1, bb_z + 3.3, mat_idx=6)
        add_uv_box(bm, bb_u, hv - sign * 1.4, 1.8, 0.08, bb_z + 2.9, bb_z + 3.95, mat_idx=4)

    # Chain-link perimeter poles + green windbreak screen along North of Basketball/Tennis
    for pu in range(12, 47, 4):
        add_uv_box(bm, pu, 49.5, 0.10, 0.10, bb_z, bb_z + 3.2, mat_idx=6)
    add_uv_box(bm, 29.0, 49.5, 34.0, 0.06, bb_z + 0.1, bb_z + 2.4, mat_idx=5)
    # Tall floodlight poles around Basketball & Tennis courts
    for lu, lv in ((12.5, 22.0), (12.5, 47.0), (30.2, 22.0), (30.2, 47.0), (46.0, 22.0), (46.0, 47.0)):
        add_uv_box(bm, lu, lv, 0.20, 0.20, bb_z, bb_z + 8.5, mat_idx=6)
        add_uv_box(bm, lu, lv, 0.8, 0.35, bb_z + 8.3, bb_z + 8.7, mat_idx=4)

    # 2. Tennis Court (u=[31.5, 45.9], v=[17.1, 48.0])
    tn_u, tn_v = 38.7, 32.5
    add_uv_box(bm, tn_u, tn_v, 14.0, 28.0, bb_z - 0.3, bb_z, mat_idx=0)
    add_uv_box(bm, tn_u, tn_v, 11.0, 0.10, bb_z, bb_z + 1.05, mat_idx=4)  # net

    # 3. Futsal Double Turf Pitch (u=[94.9, 132.7], v=[65.7, 89.0]) — striped green + blue dugouts + tall net poles
    fu_u, fu_v = 113.8, 77.3
    fu_z = terrain_z(*uv_to_xy(fu_u, fu_v), terrain_plane) + 0.12
    add_uv_box(bm, fu_u, fu_v, 38.0, 23.0, fu_z - 0.3, fu_z, mat_idx=5)
    # 3 blue dugout canopies along North fence
    for du in (103.0, 123.0):
        add_uv_box(bm, du, 88.2, 5.2, 1.8, fu_z, fu_z + 2.2, mat_idx=7)
    # Tall black net/floodlight poles around futsal
    for pu in range(95, 134, 6):
        add_uv_box(bm, pu, 65.8, 0.14, 0.14, fu_z, fu_z + 6.5, mat_idx=6)
        add_uv_box(bm, pu, 88.8, 0.14, 0.14, fu_z, fu_z + 6.5, mat_idx=6)

    # 4. Cricket Ground Center Artificial Pitch & Perimeter Track (u=[93, 93], v=[32])
    cr_u, cr_v = 93.0, 32.0
    cr_z = terrain_z(*uv_to_xy(cr_u, cr_v), terrain_plane) + 0.12
    add_uv_box(bm, cr_u, cr_v, 22.0, 3.2, cr_z, cr_z + 0.05, mat_idx=5)

    # 5. FSM Lawn Square-Chamfered Blue-Tiled Fountain Plaza + 3-Tier Fountain (non-overlapping Z to prevent Z-fighting!)
    f_u, f_v = -99.0, 17.5
    fz = terrain_z(*uv_to_xy(f_u, f_v), terrain_plane) + 0.55
    # Walkways at fz+0.05, central plaza slightly proud at fz+0.08 (eliminates Cycles coplanar black squares)
    add_uv_box(bm, f_u, f_v, 21.0, 3.6, fz - 0.45, fz + 0.04, mat_idx=0)
    add_uv_box(bm, f_u, f_v, 3.6, 75.0, fz - 0.45, fz + 0.06, mat_idx=0)
    add_uv_box(bm, f_u, f_v, 12.0, 12.0, fz - 0.45, fz + 0.09, mat_idx=0)
    # Red brick outer pool rim & turquoise inner basin + water
    add_uv_box(bm, f_u, f_v, 6.4, 6.4, fz + 0.08, fz + 0.52, mat_idx=9)
    add_uv_box(bm, f_u, f_v, 5.6, 5.6, fz + 0.10, fz + 0.44, mat_idx=11)
    add_uv_box(bm, f_u, f_v, 5.4, 5.4, fz + 0.12, fz + 0.40, mat_idx=8)
    # 3-Tier Central Fountain Pedestal & Bowls (fsm-photo-3.webp)
    add_cylinder_uv(bm, f_u, f_v, 0.35, fz + 0.12, fz + 2.45, segs=12, mat_idx=10)
    add_cylinder_uv(bm, f_u, f_v, 1.35, fz + 1.05, fz + 1.25, segs=16, mat_idx=10)
    add_cylinder_uv(bm, f_u, f_v, 0.95, fz + 1.65, fz + 1.82, segs=16, mat_idx=10)
    add_cylinder_uv(bm, f_u, f_v, 0.55, fz + 2.20, fz + 2.34, segs=16, mat_idx=10)

    return finalize_bmesh_object(
        bm, "Site_Sports_Courts_And_Fountain", col, mat_list,
        confidence="Verified",
        sources=["GIS-01", "IMG-OFF-04", "IMG-OFF-07", "VID-01", "VID-02", "VID-06"]
    )
