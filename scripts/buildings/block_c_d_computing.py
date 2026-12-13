"""Phase 2 Refined Exterior: Block C (2019) & Block D (2025) + 4-Level Skybridges + West Pergola Patio.
Consumes calibrated metrology from measurements/campus_parameters.json so both towers share
a unified horizontal datum and authentic facade divisions."""
import math
import bmesh
from core.gis_loader import load_campus_parameters, terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box, add_cylinder_uv, add_oriented_strut, add_recessed_window_wall,
    add_solar_array, uv_point_3d, finalize_bmesh_object,
)


def _add_curtain_wall_3x3(bm, face_dir, cu, cv, width, z0, z1, mat_frame, mat_glass):
    """Build a 3-pane x 3-story dark-green reflective curtain wall bay proud of recessed backing wall."""
    h = z1 - z0
    if face_dir == '+v':
        add_uv_box(bm, cu, cv - 0.14, width, 0.16, z0, z1, mat_idx=mat_glass)
        for k in range(4):
            mu = cu - width * 0.5 + width * k / 3.0
            add_uv_box(bm, mu, cv + 0.02, 0.15, 0.24, z0, z1, mat_idx=mat_frame)
        for k in range(4):
            mz = z0 + h * k / 3.0
            add_uv_box(bm, cu, cv + 0.02, width, 0.24, mz - 0.07, mz + 0.07, mat_idx=mat_frame)


def build_block_c(col, mats, terrain_plane, params=None):
    """Build calibrated Block C (2019 Computing Tower): 12 plaza colonnade bays + 11 trusses,
    L2 canopy, L3+L4 windows + corner L3 awning terraces, L5-L7 twin 3-pane curtains + open corner balconies."""
    if params is None:
        params = load_campus_parameters()["buildings"]["Block_C_Computing"]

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

    fp = params["footprint_uv"]
    uc, vc, su, sv = fp["uc"], fp["vc"], fp["su"], fp["sv"]
    u_min, u_max = uc - su * 0.5, uc + su * 0.5
    v_min, v_max = vc - sv * 0.5, vc + sv * 0.5

    z_plaza = params["shared_datum_plaza_z_m"]
    hs = params["heights_above_plaza_m"]
    z_g0 = z_plaza + params["base_z_rel_plaza"]
    z_g2 = z_plaza + hs["g_l1_top"]
    z_l2_top = z_plaza + hs["l2_top"]
    z_l3_top = z_plaza + hs["l3_top"]
    z_l4_top = z_plaza + hs["l4_cornice_top"]
    z_l7_top = z_plaza + hs["l7_roof_top"]
    z_pent_top = z_plaza + hs["penthouse_top"]

    bays = params["bay_layout"]
    tower_w = bays["tower_w_m"]

    # 1. Red-Brick North Plaza (v=[-55..-45.5]) + Hollow Basement Shell (clears B1 Cafeteria interior)
    add_uv_box(bm, uc, -50.2, su + 4.0, 9.8, z_plaza - 1.2, z_plaza + 0.18, mat_idx=6)
    add_uv_box(bm, uc, vc, su, sv, z_plaza - 4.2, z_plaza - 3.6, mat_idx=0)
    add_uv_box(bm, uc, v_min + 0.6, su, 1.2, z_plaza - 3.6, z_g0, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.6, su, 1.2, z_plaza - 3.6, z_g0, mat_idx=0)
    add_uv_box(bm, u_min + 0.5, vc, 1.0, sv, z_plaza - 3.6, z_g0, mat_idx=0)
    add_uv_box(bm, u_max - 0.6, vc, 1.2, sv, z_plaza - 3.6, z_g0, mat_idx=0)
    add_uv_box(bm, uc, vc, su, sv, z_plaza + 0.08, z_g0, mat_idx=0)

    # 2. G + L1 Double-Height Plaza Base: Corner 2-story Open Portals + 12 Central Vertical Bays + 11 Struts
    center_w = su - 15.0  # inner plaza bay span u=[-64.7, -17.0]
    add_uv_box(bm, uc, vc - 1.3, su - 1.4, sv - 3.6, z_g0, z_g2, mat_idx=0)
    # Corner End Frame Piers (open 2-story side/front gateway portal under corners, seen in tour_px1/f_006)
    for pier_u in (u_min + 1.0, u_max - 1.0):
        add_uv_box(bm, pier_u, v_max - 1.1, 2.0, 2.2, z_g0, z_g2, mat_idx=0)
    for inner_u in (u_min + 7.2, u_max - 7.2):
        add_uv_box(bm, inner_u, v_max - 1.0, 1.8, 2.0, z_g0, z_g2, mat_idx=0)
    # Recessed back wall inside East/West open corner portals
    add_uv_box(bm, u_min + 4.1, v_max - 3.0, 4.4, 0.5, z_g0, z_g2, mat_idx=0)
    add_uv_box(bm, u_max - 4.1, v_max - 3.0, 4.4, 0.5, z_g0, z_g2, mat_idx=0)

    # 12 double-height glazed colonnade bays + 11 diagonal plaza struts
    n_cbays = bays["plaza_colonnade_bays"]
    bay_span = (u_max - 8.1) - (u_min + 8.1)  # ~46.5m across 12 bays (~3.88m pitch)
    pitch_c = bay_span / n_cbays
    for b in range(n_cbays):
        bu = (u_min + 8.1) + (b + 0.5) * pitch_c
        add_uv_box(bm, bu - pitch_c * 0.48, v_max - 1.4, 1.05, 0.9, z_g0, z_g2, mat_idx=0)
        if b == n_cbays - 1:
            add_uv_box(bm, bu + pitch_c * 0.48, v_max - 1.4, 1.05, 0.9, z_g0, z_g2, mat_idx=0)
        add_uv_box(bm, bu, v_max - 1.8, pitch_c - 1.1, 0.14, z_g0 + 0.25, z_g2 - 0.35, mat_idx=1)

    n_trusses = bays["diagonal_trusses"]
    for t_idx in range(n_trusses):
        tu_post = (u_min + 8.4) + t_idx * (bay_span / (n_trusses - 1))
        # Tall slender white plaza column out at v_max + 4.0m
        add_uv_box(bm, tu_post, v_max + 3.9, 0.20, 0.20, z_plaza, z_g2 - 2.1, mat_idx=3)
        # Sloping diagonal truss arm rising back to L1/L2 fascia
        p_top = uv_point_3d(tu_post, v_max - 0.15, z_g2 - 0.25)
        p_bot = uv_point_3d(tu_post, v_max + 3.85, z_g2 - 2.45)
        add_oriented_strut(bm, p_bot, p_top, 0.22, 0.28, mat_idx=3)
        # Small angled brace back down toward colonnade pier
        add_oriented_strut(bm, uv_point_3d(tu_post, v_max + 1.8, z_g2 - 1.3),
                           uv_point_3d(tu_post, v_max - 0.15, z_g2 - 2.2), 0.14, 0.16, mat_idx=3)

    # 3. Level 2 Open Terrace + Continuous Center Canopy Awning
    add_uv_box(bm, uc, vc - 1.9, su - 1.6, sv - 4.4, z_g2, z_l2_top, mat_idx=0)
    # Recessed back glazed terrace wall + steel railing
    add_uv_box(bm, uc, v_max - 3.6, su - 15.0, 0.16, z_g2 + 0.15, z_l2_top - 0.25, mat_idx=1)
    add_uv_box(bm, uc, v_max - 0.35, su - 14.0, 0.08, z_g2 + 0.9, z_g2 + 1.0, mat_idx=4)
    # Corner L2 open loggias
    for cu_c in (u_min + 4.0, u_max - 4.0):
        add_uv_box(bm, cu_c, v_max - 0.3, 7.6, 0.6, z_g2, z_g2 + 0.9, mat_idx=0)
        add_uv_box(bm, cu_c - 3.4, v_max - 0.3, 0.8, 0.6, z_g2, z_l2_top, mat_idx=0)
        add_uv_box(bm, cu_c + 3.4, v_max - 0.3, 0.8, 0.6, z_g2, z_l2_top, mat_idx=0)

    # Central L2 sloped canopy roof (white segmented canopy + steel posts)
    w_c_can = su - 16.0
    p0 = uv_point_3d(uc - w_c_can * 0.5, v_max + 0.4, z_g2 + 2.65)
    p1 = uv_point_3d(uc + w_c_can * 0.5, v_max + 0.4, z_g2 + 2.65)
    p2 = uv_point_3d(uc + w_c_can * 0.5, v_max - 3.6, z_l2_top - 0.05)
    p3 = uv_point_3d(uc - w_c_can * 0.5, v_max - 3.6, z_l2_top - 0.05)
    fc = bm.faces.new([bm.verts.new(p) for p in (p0, p1, p2, p3)]); fc.material_index = 3
    for k_p in range(10):
        pu = uc - w_c_can * 0.48 + w_c_can * 0.96 * k_p / 9.0
        add_uv_box(bm, pu, v_max - 0.15, 0.14, 0.14, z_g2, z_g2 + 2.65, mat_idx=4)

    # 4. Levels 3 & 4 (Two mid floors with 13 window bays in center; Corner L3 has raised sloped awnings!)
    v_main_max = v_max - 1.6
    v_main_c = (v_min + v_main_max) * 0.5
    d_main = v_main_max - v_min
    add_uv_box(bm, uc, v_main_c - 0.4, su - 1.2, d_main - 0.8, z_l2_top - 0.1, z_l2_top + 0.25, mat_idx=0)
    add_uv_box(bm, uc, v_main_c - 0.4, su - 1.2, d_main - 0.8, z_l3_top, z_l4_top, mat_idx=0)

    # Center L3 + L4 punched window grid (13 bays across inner 46m -> 3.55m pitch)
    inner_w_mid = su - 18.0
    pitch_m = inner_w_mid / 13.0
    add_recessed_window_wall(bm, '+v', uc, v_main_max - 0.3, pitch_m, 0.65, z_l2_top, z_l3_top, 13, 1.85, 1.95, 0.85, 0, 2, 1)
    add_recessed_window_wall(bm, '+v', uc, v_main_max - 0.3, pitch_m, 0.65, z_l3_top, z_l4_top - 0.35, 13, 1.85, 1.95, 0.85, 0, 2, 1)

    # Corner L3 Terraces with stepped sloped awnings (seen in tour_px1/f_006 & promo_3am/f_004!) + L4 tower punch
    for tu_sgn in (-1.0, 1.0):
        t_outer = uc + tu_sgn * (su * 0.5 - 4.2)
        t_inner = uc + tu_sgn * (su * 0.5 - 9.8)
        # L3 raised white corner awning over open corner terrace
        p0 = uv_point_3d(t_outer - 3.8, v_max + 0.2, z_l2_top + 2.55)
        p1 = uv_point_3d(t_outer + 3.8, v_max + 0.2, z_l2_top + 2.55)
        p2 = uv_point_3d(t_outer + 3.8, v_main_max - 2.6, z_l3_top - 0.05)
        p3 = uv_point_3d(t_outer - 3.8, v_main_max - 2.6, z_l3_top - 0.05)
        ft = bm.faces.new([bm.verts.new(p) for p in (p0, p1, p2, p3)]); ft.material_index = 3
        add_uv_box(bm, t_outer, v_main_max - 0.4, 7.6, 0.1, z_l2_top + 0.9, z_l2_top + 1.0, mat_idx=4)
        # Inner corner punched window L3 & L4
        add_recessed_window_wall(bm, '+v', t_inner, v_main_max - 0.3, 3.0, 0.65, z_l2_top, z_l3_top, 1, 1.65, 1.95, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', t_inner, v_main_max - 0.3, 3.0, 0.65, z_l3_top, z_l4_top - 0.35, 1, 1.65, 1.95, 0.85, 0, 2, 1)

    # Bold Horizontal Cornice Ledge above Level 4
    add_uv_box(bm, uc, v_main_c + 0.2, su + 0.9, d_main + 1.1, z_l4_top - 0.42, z_l4_top + 0.12, mat_idx=0)

    # 5. Levels 5, 6, 7 — Flanking Corner Towers (with 3-story open side balconies!) + Central 2+3+3+3+2 Grid
    fl_h = (z_l7_top - z_l4_top) / 3.0  # ~4.13m each floor
    for tu in (u_min + tower_w * 0.5, u_max - tower_w * 0.5):
        outer_sign = -1.0 if tu < uc else 1.0
        # Recessed corner block + open 3-story East/West corner balconies
        add_uv_box(bm, tu - outer_sign * 1.4, v_main_c - 0.3, tower_w - 3.0, d_main - 0.6, z_l4_top, z_l7_top, mat_idx=0)
        # Outer corner pier column + horizontal floor slabs for stacked open corner balconies
        add_uv_box(bm, tu + outer_sign * (tower_w * 0.5 - 0.6), v_main_max - 0.5, 1.2, 1.0, z_l4_top, z_l7_top, mat_idx=0)
        for fl in range(3):
            fz0 = z_l4_top + fl * fl_h
            add_uv_box(bm, tu + outer_sign * 2.5, v_main_max - 1.6, 4.6, 3.2, fz0, fz0 + 0.28, mat_idx=0)
            add_uv_box(bm, tu + outer_sign * 2.5, v_main_max - 0.08, 4.4, 0.08, fz0 + 0.95, fz0 + 1.05, mat_idx=4)
            # Inner window column inside each tower
            inner_u = tu - outer_sign * (tower_w * 0.5 - 1.8)
            add_recessed_window_wall(bm, '+v', inner_u, v_main_max - 0.25, 3.0, 0.6, fz0, fz0 + fl_h, 1, 1.75, 2.25, 0.80, 0, 2, 1)

    # Central Recessed Upper Span: 2 cols + 3-pane Curtain + 3 cols + 3-pane Curtain + 2 cols
    # Core backing set back -0.60m behind v_rec_front so recessed windows & curtain glass read crisp!
    v_rec_front = v_main_max - 1.3
    center_span = su - 2 * tower_w  # ~39.9m
    add_uv_box(bm, uc, (v_min + v_rec_front - 0.60) * 0.5, center_span, (v_rec_front - 0.60) - v_min, z_l4_top, z_l7_top, mat_idx=0)
    col_p = 3.0
    for fl in range(3):
        fz0 = z_l4_top + fl * fl_h
        add_recessed_window_wall(bm, '+v', uc - 16.5, v_rec_front - 0.28, col_p, 0.56, fz0, fz0 + fl_h, 2, 1.75, 2.25, 0.80, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc,        v_rec_front - 0.28, col_p, 0.56, fz0, fz0 + fl_h, 3, 1.75, 2.25, 0.80, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc + 16.5, v_rec_front - 0.28, col_p, 0.56, fz0, fz0 + fl_h, 2, 1.75, 2.25, 0.80, 0, 2, 1)
    _add_curtain_wall_3x3(bm, '+v', uc - 9.0, v_rec_front, 8.4, z_l4_top + 0.15, z_l7_top - 0.25, 2, 1)
    _add_curtain_wall_3x3(bm, '+v', uc + 9.0, v_rec_front, 8.4, z_l4_top + 0.15, z_l7_top - 0.25, 2, 1)
    # Protruding Vertical Architectural Fin Blades across masonry bays (7 blades + top cornice beam)
    fin_offsets = (-19.5, -16.5, -13.5, -4.5, -1.5, 1.5, 4.5, 13.5, 16.5, 19.5)
    for fu in fin_offsets:
        add_uv_box(bm, uc + fu, v_rec_front + 0.45, 0.28, 0.90, z_l4_top, z_l7_top + 0.2, mat_idx=0)
    add_uv_box(bm, uc, v_rec_front + 0.15, center_span, 1.4, z_l7_top - 0.5, z_l7_top + 0.3, mat_idx=0)

    # Rear & Side Walls
    for fl in range(6):
        fz0 = z_g2 + fl * 3.9
        add_recessed_window_wall(bm, '-v', uc, v_min + 0.3, 4.8, 0.6, fz0, fz0 + 3.9, 11, 2.0, 1.9, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '-u', u_min + 0.3, v_main_c, 4.6, 0.6, fz0, fz0 + 3.9, 4, 2.0, 1.9, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '+u', u_max - 0.3, v_main_c, 4.6, 0.6, fz0, fz0 + 3.9, 4, 2.0, 1.9, 0.85, 0, 2, 1)

    # 6. Main Roof Parapet + Corner Penthouse Towers with Sloped PV Racks + Central Solar
    add_uv_box(bm, uc, v_main_c, su, d_main, z_l7_top - 0.1, z_l7_top + 0.6, mat_idx=0)
    pent_h = z_pent_top - z_l7_top
    for tu in (u_min + tower_w * 0.5, u_max - tower_w * 0.5):
        add_uv_box(bm, tu, v_main_c, tower_w - 0.8, d_main - 2.0, z_l7_top, z_pent_top, mat_idx=0)
        add_solar_array(bm, tu - 4.0, tu + 4.0, v_main_c - 6.0, v_main_c + 6.0, z_pent_top, row_spacing=2.6, panel_depth=1.8, tilt_deg=20, mat_pv=5, mat_steel=4, along_u=True)
    add_solar_array(bm, u_min + 12.5, u_max - 12.5, v_min + 2.5, v_main_max - 2.5, z_l7_top + 0.6, row_spacing=2.6, panel_depth=1.8, tilt_deg=20, mat_pv=5, mat_steel=4, along_u=True)
    add_uv_box(bm, u_min + 0.5, v_max + 0.05, 0.9, 0.08, z_g0 + 2.4, z_g0 + 3.3, mat_idx=8)

    # 7. Block C North Plaza Outdoor Cafeteria Pergola & Picnic Tables (S-01 Corrected!)
    # Placed directly on Block C's North Red-Brick Plaza (walk_6p8/f_021, f_024, walk_omh/f_015, tour_wk/f_023, f_024)
    perg_cfg = params.get("north_cafeteria_pergola", {
        "u_min": -64.5, "u_max": -17.0, "v_min": -54.4, "v_max": -46.2,
        "pergola_h_m": 5.1, "table_rows": 3, "tables_per_row": 7,
    })
    pu0, pu1 = perg_cfg["u_min"], perg_cfg["u_max"]
    pv0, pv1 = perg_cfg["v_min"], perg_cfg["v_max"]
    p_uc, p_vc = 0.5 * (pu0 + pu1), 0.5 * (pv0 + pv1)
    p_su, p_sv = pu1 - pu0, pv1 - pv0
    z_perg = z_plaza + perg_cfg["pergola_h_m"]

    # Tall cream steel pergola columns along North edge (v=pv1) & cross beams tying back to Block C fascia
    n_bays_p = 10
    for b_idx in range(n_bays_p + 1):
        pu_p = pu0 + p_su * b_idx / n_bays_p
        add_uv_box(bm, pu_p, pv1, 0.16, 0.16, z_plaza + 0.18, z_perg, mat_idx=3)
        add_uv_box(bm, pu_p, pv0 + 0.25, 0.16, 0.16, z_plaza + 0.18, z_perg, mat_idx=3)
        add_uv_box(bm, pu_p, p_vc, 0.14, p_sv, z_perg - 0.22, z_perg, mat_idx=3)
    # Longitudinal purlins & folded retractable canopy awnings
    for lv_p in (pv0 + 0.3, p_vc - 1.2, p_vc + 1.2, pv1):
        add_uv_box(bm, p_uc, lv_p, p_su + 0.2, 0.12, z_perg - 0.18, z_perg - 0.04, mat_idx=3)
    for b_idx in range(n_bays_p):
        if b_idx % 2 == 0:
            bu_a = pu0 + p_su * (b_idx + 0.5) / n_bays_p
            add_uv_box(bm, bu_a, p_vc, p_su / n_bays_p - 0.2, p_sv - 0.8, z_perg - 0.35, z_perg - 0.24, mat_idx=3)

    # 3 longitudinal rows of green round/octagonal picnic tables with circular benches (West/center 38m of plaza)
    n_rows_t = perg_cfg["table_rows"]
    n_cols_t = perg_cfg["tables_per_row"]
    for r_i in range(n_rows_t):
        tv = pv0 + 1.4 + r_i * ((p_sv - 2.6) / max(1, n_rows_t - 1))
        for c_i in range(n_cols_t):
            tu = (pu0 + 2.2) + c_i * 5.2
            add_cylinder_uv(bm, tu, tv, 0.68, z_plaza + 0.72, z_plaza + 0.78, segs=8, mat_idx=7)
            add_cylinder_uv(bm, tu, tv, 0.96, z_plaza + 0.40, z_plaza + 0.45, segs=8, mat_idx=7)
            add_cylinder_uv(bm, tu, tv, 0.18, z_plaza + 0.18, z_plaza + 0.72, segs=8, mat_idx=4)

    # 8. Block B–C Lower Alley Passage, Retaining Wall/Ramp/Stairs & Overhead Connector Bridge (S-04)
    alley_u = u_min - 3.4  # -75.57 (midway between Block B u=-79.0 and Block C u=-72.17)
    z_alley = z_plaza - 1.35
    add_uv_box(bm, alley_u, -64.0, 6.8, 36.0, z_alley - 0.5, z_alley, mat_idx=9)
    # Concrete retaining wall + stainless steel handrail + stepped ramp at North exit of B–C alley (v=-48..-45)
    add_uv_box(bm, alley_u, -45.6, 6.8, 0.35, z_alley, z_plaza + 0.25, mat_idx=0)
    add_uv_box(bm, alley_u, -45.6, 6.8, 0.08, z_plaza + 1.05, z_plaza + 1.15, mat_idx=4)
    for step_i in range(6):
        add_uv_box(bm, alley_u + 1.8, -46.2 - step_i * 0.45, 2.2, 0.45, z_alley, z_plaza + 0.18 - step_i * 0.22, mat_idx=9)
    # Overhead covered L1/L2 enclosed/canopied connector bridge between Block B East (u=-79.0) and Block C West (u=-72.17)
    # Verified in drone_l93/frame_003.jpg & 6p8_west_04_t425.0.jpg: aligned to Block B L1/L2 (v=-74.6, span=7.0m, width=5.6m)
    br_v = -74.6
    br_w = 5.6
    br_span = 7.05
    # L1 deck & ceiling/L2 deck matching Block B/C floor levels
    add_uv_box(bm, alley_u, br_v, br_span, br_w, z_g2 - 0.32, z_g2 + 0.04, mat_idx=0)
    add_uv_box(bm, alley_u, br_v, br_span, br_w, z_l2_top - 0.32, z_l2_top + 0.04, mat_idx=0)
    # L1 & L2 solid parapet lower spandrels + glazed horizontal gallery ribbons on N/S bridge sides
    for sgn_b in (-1.0, 1.0):
        sv = br_v + sgn_b * (0.5 * br_w - 0.16)
        add_uv_box(bm, alley_u, sv, br_span, 0.28, z_g2 + 0.04, z_g2 + 1.05, mat_idx=0)
        add_uv_box(bm, alley_u, sv, br_span - 0.20, 0.12, z_g2 + 1.05, z_g2 + 2.75, mat_idx=3)
        add_uv_box(bm, alley_u, sv, br_span, 0.28, z_g2 + 2.75, z_l2_top - 0.32, mat_idx=0)
        add_uv_box(bm, alley_u, sv, br_span, 0.28, z_l2_top + 0.04, z_l2_top + 1.10, mat_idx=0)
        add_uv_box(bm, alley_u, sv, br_span - 0.20, 0.12, z_l2_top + 1.10, z_l2_top + 2.85, mat_idx=3)
    # Upper roof beam & pitched white corrugated canopy roof over L2 walkway (6p8_west_04_t425.0)
    z_br_roof = z_l2_top + 3.20
    add_uv_box(bm, alley_u, br_v, br_span + 0.20, br_w + 0.30, z_br_roof - 0.20, z_br_roof, mat_idx=0)
    add_uv_box(bm, alley_u, br_v, br_span + 0.40, br_w + 0.60, z_br_roof, z_br_roof + 0.38, mat_idx=8)

    return finalize_bmesh_object(
        bm, "Block_C_Computing", col, mat_list,
        confidence=params["confidence"],
        sources=params["sources"],
        notes="Phase 3 corrected Block C: cafeteria pergola & green picnic tables moved onto North Plaza; B-C alley replaced with retaining ramp & B-C bridge"
    )


def build_block_d_and_skybridges(col, mats, terrain_plane, params=None):
    """Build calibrated Block D (2025 East Wing) at identical skyline/floor datum as Block C
    plus 4-level enclosed skybridges spanning the ~9.67m alley."""
    if params is None:
        params = load_campus_parameters()["buildings"]["Block_D_Computing"]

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

    fp = params["footprint_uv"]
    uc, vc, su, sv = fp["uc"], fp["vc"], fp["su"], fp["sv"]
    u_min, u_max = uc - su * 0.5, uc + su * 0.5
    v_min, v_max = vc - sv * 0.5, vc + sv * 0.5

    z_plaza = params["shared_datum_plaza_z_m"]
    hs = params["heights_above_plaza_m"]
    z_sub0 = params["semi_basement_bot_z_m"]
    z_g0 = z_plaza + hs["base_top"]
    z_g2 = z_plaza + hs["g_l1_top"]
    z_l2_top = z_plaza + hs["l2_top"]
    z_l3_top = z_plaza + hs["l3_top"]
    z_l4_top = z_plaza + hs["l4_cornice_top"]
    z_l7_top = z_plaza + hs["l7_roof_top"]
    z_pent_top = z_plaza + hs["penthouse_top"]

    bays = params["bay_layout"]
    etw = bays["east_tower_w_m"]
    wtw = bays["west_tower_w_m"]

    # 1. Exposed Semi-Basement Clerestory Plinth (extends down to graded East yard)
    add_uv_box(bm, uc, vc, su, sv, z_sub0 - 0.8, z_g0, mat_idx=0)
    add_recessed_window_wall(bm, '+v', uc - 2.0, v_max - 0.25, 4.4, 0.5, z_plaza - 1.0, z_g0, 12, 1.8, 0.85, 0.35, 0, 2, 1)

    # 2. G + L1 Double-Height Base: NO struts, Alternating Tall/Narrow Glazing across center + Tower Slits
    add_uv_box(bm, uc, vc - 0.5, su - 1.0, sv - 1.2, z_g0, z_g2, mat_idx=0)
    # East Tower (right-most in photos / East corner): 5 vertical slits (1 short + 4 tall)
    et_u = u_max - etw * 0.5
    add_recessed_window_wall(bm, '+v', et_u, v_max - 0.25, etw / 4.2, 0.6, z_g0, z_g2, 4, 1.25, 5.8, 0.65, 0, 2, 1)
    # West Tower (skybridge side): 4 tall vertical slits
    wt_u = u_min + wtw * 0.5
    add_recessed_window_wall(bm, '+v', wt_u, v_max - 0.25, wtw / 4.2, 0.6, z_g0, z_g2, 4, 1.25, 5.8, 0.65, 0, 2, 1)
    # Center span (su - etw - wtw ~ 38.7m): 10 alternating narrow/wide tall bays
    c_u0 = u_min + wtw
    c_w = su - etw - wtw
    pitch_d = c_w / 10.0
    for b in range(10):
        bu = c_u0 + (b + 0.5) * pitch_d
        gw = 2.35 if (b % 2 == 1) else 1.25
        add_recessed_window_wall(bm, '+v', bu, v_max - 0.25, pitch_d, 0.6, z_g0, z_g2, 1, gw, 5.8, 0.65, 0, 2, 1)

    # 3. Level 2 — 5-Bay Horizontal Open Loggia in center + 4 short square windows on BOTH towers
    add_uv_box(bm, uc, v_max + 0.1, su + 0.4, 0.8, z_g2 - 0.25, z_g2 + 0.15, mat_idx=0)  # L1/L2 cornice tray
    add_uv_box(bm, uc, vc - 1.4, su - 1.4, sv - 3.0, z_g2, z_l2_top, mat_idx=0)
    for p_idx in range(6):
        pu = c_u0 + p_idx * (c_w / 5.0)
        add_uv_box(bm, pu, v_max - 0.35, 1.05, 0.7, z_g2, z_l2_top, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.35, c_w, 0.08, z_g2 + 0.9, z_g2 + 1.0, mat_idx=3)
    add_uv_box(bm, uc, v_max - 1.9, c_w, 0.14, z_g2 + 0.2, z_l2_top - 0.2, mat_idx=1)
    for tu, tw in ((et_u, etw), (wt_u, wtw)):
        add_recessed_window_wall(bm, '+v', tu, v_max - 0.25, tw / 4.2, 0.6, z_g2, z_l2_top, 4, 1.25, 2.0, 0.75, 0, 2, 1)

    # 4. Levels 3 & 4 — Center: TWO floors of 10 punched square windows; Corner Towers: 2-story Continuous Slits!
    add_uv_box(bm, uc, vc - 0.4, su - 1.0, sv - 0.8, z_l2_top, z_l4_top, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.15, c_w, 0.08, z_l2_top + 0.85, z_l2_top + 0.95, mat_idx=3)
    add_recessed_window_wall(bm, '+v', uc, v_max - 0.25, c_w / 10.0, 0.6, z_l2_top, z_l3_top, 10, 1.85, 1.95, 0.85, 0, 2, 1)
    add_recessed_window_wall(bm, '+v', uc, v_max - 0.25, c_w / 10.0, 0.6, z_l3_top, z_l4_top - 0.35, 10, 1.85, 1.95, 0.85, 0, 2, 1)
    # 2-story continuous slits spanning L3+L4 on both corner towers
    for tu, tw in ((et_u, etw), (wt_u, wtw)):
        add_recessed_window_wall(bm, '+v', tu, v_max - 0.25, tw / 4.2, 0.6, z_l2_top, z_l4_top - 0.25, 4, 1.25, (z_l4_top - z_l2_top) - 1.0, 0.50, 0, 2, 1)
    # Bold projecting horizontal cornice slab above L4
    add_uv_box(bm, uc, vc + 0.2, su + 0.9, sv + 1.0, z_l4_top - 0.42, z_l4_top + 0.12, mat_idx=0)

    # 5. Levels 5, 6, 7 — Projecting Full-Height Corner Towers (4 wide 3-story slits + zero coplanar overlap!)
    v_tower_front = v_max + 0.45
    fl_h = (z_l7_top - z_l4_top) / 3.0
    for tu, tw, is_west in ((et_u, etw, False), (wt_u, wtw, True)):
        if not is_west:
            add_uv_box(bm, tu, (v_min + v_tower_front) * 0.5, tw, v_tower_front - v_min, z_l4_top, z_pent_top, mat_idx=0)
            # East Tower L8 rooftop utility bulkhead set cleanly inside East roof zone (campus-1.webp top left)
            add_uv_box(bm, tu - tw * 0.5 - 3.5, v_min + 7.5, 11.0, 13.0, z_l7_top, z_pent_top + 0.4, mat_idx=0)
        else:
            # West Tower split strictly non-overlapping so 3 hollow stacked side balconies open toward Skybridges!
            add_uv_box(bm, tu + 1.4, (v_min + v_tower_front) * 0.5, tw - 2.8, v_tower_front - v_min, z_l4_top, z_pent_top, mat_idx=0)
            add_uv_box(bm, tu - tw * 0.5 + 1.4, v_min + 7.5, 2.8, 15.0, z_l4_top, z_pent_top, mat_idx=0)
            add_uv_box(bm, tu - tw * 0.5 + 0.45, v_tower_front - 0.5, 0.9, 1.0, z_l4_top, z_l7_top, mat_idx=0)
            # Top fascia ONLY over the outer 2.8m balcony strip (zero coplanar clash with inner tu+1.4 block!)
            add_uv_box(bm, tu - tw * 0.5 + 1.4, (v_min + 15.0 + v_tower_front) * 0.5, 2.8, v_tower_front - (v_min + 15.0), z_l7_top, z_pent_top, mat_idx=0)
            for fl in range(3):
                fz0 = z_l4_top + fl * fl_h
                add_uv_box(bm, tu - tw * 0.5 + 1.4, v_tower_front - 6.2, 2.8, 11.4, fz0, fz0 + 0.28, mat_idx=0)
                add_uv_box(bm, tu - tw * 0.5 + 0.08, v_tower_front - 6.2, 0.08, 11.0, fz0 + 0.95, fz0 + 1.05, mat_idx=3)
        # 4 WIDE full-height 3-story recessed vertical dark-glass slits spanning L5-L7
        slit_pitch = (tw - 2.0) / 4.0
        for s_idx in range(4):
            su_s = tu - (tw - 2.0) * 0.5 + (s_idx + 0.5) * slit_pitch
            add_uv_box(bm, su_s, v_tower_front - 0.05, 1.55, 0.30, z_l4_top + 0.70, z_l7_top - 0.60, mat_idx=2)
            add_uv_box(bm, su_s, v_tower_front + 0.06, 1.38, 0.14, z_l4_top + 0.75, z_l7_top - 0.65, mat_idx=1)

    # Recessed Central Curtain & Window Bays (backing pushed -0.60m back so upper windows & curtains pop cleanly!)
    v_rec_front = v_max - 1.2
    add_uv_box(bm, uc, (v_min + v_rec_front - 0.60) * 0.5, c_w, (v_rec_front - 0.60) - v_min, z_l4_top, z_l7_top, mat_idx=0)
    for fl in range(3):
        fz0 = z_l4_top + fl * fl_h
        add_recessed_window_wall(bm, '+v', uc - 16.0, v_rec_front - 0.28, 2.9, 0.56, fz0, fz0 + fl_h, 2, 1.70, 2.25, 0.80, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc,        v_rec_front - 0.28, 2.9, 0.56, fz0, fz0 + fl_h, 3, 1.70, 2.25, 0.80, 0, 2, 1)
        add_recessed_window_wall(bm, '+v', uc + 16.0, v_rec_front - 0.28, 2.9, 0.56, fz0, fz0 + fl_h, 2, 1.70, 2.25, 0.80, 0, 2, 1)
    _add_curtain_wall_3x3(bm, '+v', uc - 8.7, v_rec_front, 8.6, z_l4_top + 0.15, z_l7_top - 0.25, 2, 1)
    _add_curtain_wall_3x3(bm, '+v', uc + 8.7, v_rec_front, 8.6, z_l4_top + 0.15, z_l7_top - 0.25, 2, 1)
    for fu in (-19.0, -16.0, -13.0, -4.4, -1.5, 1.5, 4.4, 13.0, 16.0, 19.0):
        add_uv_box(bm, uc + fu, v_rec_front + 0.45, 0.26, 0.90, z_l4_top, z_l7_top + 0.2, mat_idx=0)
    add_uv_box(bm, uc, v_rec_front + 0.15, c_w, 1.4, z_l7_top - 0.5, z_l7_top + 0.3, mat_idx=0)

    # Rear & Side Walls + West Open Balcony Cutouts (L1-L6 facing Skybridge alley, seen in campus-1.webp)
    for fl in range(7):
        fz0 = z_g0 + fl * 3.9
        add_recessed_window_wall(bm, '-v', uc, v_min + 0.3, 4.8, 0.6, fz0, fz0 + 3.9, 11, 2.0, 1.9, 0.85, 0, 2, 1)
        add_recessed_window_wall(bm, '+u', u_max - 0.3, vc, 4.6, 0.6, fz0, fz0 + 3.9, 4, 2.0, 1.9, 0.85, 0, 2, 1)
        if fl >= 1:
            # West tower open side balcony cutouts + steel railings facing Block C skybridges
            add_uv_box(bm, u_min - 0.1, vc + 5.0, 0.9, 9.0, fz0, fz0 + 0.28, mat_idx=0)
            add_uv_box(bm, u_min - 0.45, vc + 5.0, 0.08, 8.8, fz0 + 0.95, fz0 + 1.05, mat_idx=3)
            add_recessed_window_wall(bm, '-u', u_min + 0.3, vc - 6.0, 4.6, 0.6, fz0, fz0 + 3.9, 2, 2.0, 1.9, 0.85, 0, 2, 1)

    # Panoramic Glass Elevator Core (Oct 2026 South shaft addition)
    add_uv_box(bm, uc - 8.0, v_min - 1.1, 3.4, 2.2, z_sub0, z_pent_top, mat_idx=3)
    add_uv_box(bm, uc - 8.0, v_min - 1.15, 2.6, 2.1, z_sub0 + 0.4, z_pent_top - 0.4, mat_idx=6)

    # 6. Roof Slab & Solar Array
    add_uv_box(bm, uc, vc, su, sv, z_l7_top - 0.1, z_l7_top + 0.6, mat_idx=0)
    add_solar_array(bm, u_min + etw, u_max - wtw, v_min + 2.5, v_max - 2.5, z_l7_top + 0.6, row_spacing=2.6, panel_depth=1.8, tilt_deg=20, mat_pv=4, mat_steel=3, along_u=True)

    # 7. Four Enclosed Glazed Skybridges (L2, L3, L4, L5) spanning ~9.67m alley (u = -9.47 .. +0.20)
    c_u_east = -9.47
    sb_u = (c_u_east + u_min) * 0.5
    sb_len = max(6.0, u_min - c_u_east) + 0.4
    sb_v = -66.5
    for sz_rel in params["skybridge_levels_above_plaza"]:
        sz0 = z_plaza + sz_rel - 3.3
        sz1 = z_plaza + sz_rel - 0.1
        add_uv_box(bm, sb_u, sb_v, sb_len, 4.4, sz0, sz0 + 0.38, mat_idx=0)
        add_uv_box(bm, sb_u, sb_v, sb_len, 4.4, sz1 - 0.35, sz1, mat_idx=0)
        add_uv_box(bm, sb_u, sb_v + 2.05, sb_len, 0.14, sz0 + 0.38, sz1 - 0.35, mat_idx=1)
        add_uv_box(bm, sb_u, sb_v - 2.05, sb_len, 0.14, sz0 + 0.38, sz1 - 0.35, mat_idx=1)
        for mu in (sb_u - 2.8, sb_u, sb_u + 2.8):
            add_uv_box(bm, mu, sb_v, 0.16, 4.45, sz0 + 0.35, sz1 - 0.30, mat_idx=2)

    return finalize_bmesh_object(
        bm, "Block_D_Computing", col, mat_list,
        confidence=params["confidence"],
        sources=params["sources"],
        notes="Phase 2 calibrated Block D: shared C/D horizontal datum, 4 wide 3-story tower slits, 5-bay L2 open loggia, West open balconies, 4 skybridges"
    )
