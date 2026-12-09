"""Block A (FAST School of Management) Phase 3 architectural reconstruction.

Reconstructed from calibrated multi-view bundle adjustment, perspective-rectified
East facade (20 px/m), 4K axial elevation (`fsm-photo-3.webp`), and registered PyCOLMAP
SfM point cloud:
  - True 21-bay East facade (`7` South Wing + `7` Center Pavilion + `7` North Wing)
    plus `3.10 m` SE & NE corner wrap volumes (`75.60 m` total v-span).
  - Asymmetric G-floor: open `2.0 m` shaded walkway colonnade on South Wing + outer
    South Pavilion bay; enclosed recessed arched bays with windows on North Wing.
  - 3-facet trapezoidal bowed oriels on L1 & L2; proud overhanging L3 soffits
    (`+0.35 m` wings, `+0.85 m` Center Pavilion) supported by stone corbels with
    projecting box windows (extra-wide 3-pane #4 window above East Portal).
  - 2-story dark-glass wraps across L2+L3 at all four corners with masonry G+L1 below,
    flanked by tall cylindrical corner columns and turquoise corner/portal domelets.
  - Modular editable sub-objects parented to `Block_A_FSM`: `Block_A_East_Landing`,
    `Block_A_Dome`, and `Block_A_Roof_Structures`.
"""
import bmesh
from core.gis_loader import terrain_z, uv_to_xy
from core.arch_primitives import (
    add_uv_box,
    add_cylinder_uv,
    add_recessed_window_wall,
    add_trapezoidal_oriel_wall,
    add_projecting_box_window_wall,
    add_arched_arcade_wall,
    add_corbel_brackets,
    add_block_a_dome,
    add_turquoise_dome,
    add_solar_array,
    finalize_bmesh_object,
)


def _parent_child(child, parent):
    """Parent sub-component to Block_A_FSM keeping world coordinates unchanged."""
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


def _add_corner_wrap(bm, corner_name, u_corner, v_corner, sign_u, sign_v,
                     cw, z_base, z_g0, z_g1, z_l1, z_l2, z_l3, z_roof_top,
                     mat_wall, mat_brick, mat_teal, mat_glass, mat_frame):
    """Build 2-story L2+L3 dark-glass corner wrap, G/L1 masonry pier below, and corner columns."""
    u0 = u_corner if sign_u < 0 else u_corner - cw
    u1 = u_corner + cw if sign_u < 0 else u_corner
    v0 = v_corner if sign_v < 0 else v_corner - cw
    v1 = v_corner + cw if sign_v < 0 else v_corner
    cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)

    # Lower G + L1 solid masonry corner pier (down to z_base to cover terrain slope)
    add_uv_box(bm, cu, cv, cw, cw, z_base, z_l1, mat_idx=mat_wall)
    # Peach-brick dado plinth on exposed G corner band
    add_uv_box(bm, cu + sign_u * 0.03, cv + sign_v * 0.03, cw + 0.04, cw + 0.04,
               z_base, z_g0 + 0.25, mat_idx=mat_brick)

    # Corner window details on G and L1 (narrow slit on +/-u East/West wrap, standard on +/-v North/South wrap)
    u_face = u_corner
    v_face = v_corner
    add_uv_box(bm, u_face + sign_u * 0.02, cv, 0.14, 0.44, z_g1 + 0.90, z_g1 + 2.55, mat_idx=mat_glass)
    add_uv_box(bm, u_face + sign_u * 0.04, cv, 0.06, 0.50, z_g1 + 0.88, z_g1 + 2.58, mat_idx=mat_frame)
    add_uv_box(bm, u_face + sign_u * 0.02, cv, 0.14, 0.44, z_g0 + 0.95, z_g0 + 2.90, mat_idx=mat_glass)
    add_uv_box(bm, cu, v_face + sign_v * 0.02, 1.35, 0.14, z_g1 + 0.92, z_g1 + 2.48, mat_idx=mat_glass)
    add_uv_box(bm, cu, v_face + sign_v * 0.02, 1.35, 0.14, z_g0 + 0.92, z_g0 + 2.95, mat_idx=mat_glass)

    # L2 + L3 continuous 2-story dark curtain-glass wrap (z_l1 .. z_l3)
    core_w = cw - 0.42
    add_uv_box(bm, cu - sign_u * 0.21, cv - sign_v * 0.21, core_w, core_w,
               z_l1, z_roof_top, mat_idx=mat_wall)
    glass_w = cw - 0.18
    g_cu = cu - sign_u * 0.04
    g_cv = cv - sign_v * 0.04
    add_uv_box(bm, g_cu, g_cv, glass_w, glass_w, z_l1 + 0.06, z_l3 - 0.04, mat_idx=mat_glass)

    # Horizontal cream stone floor-slab band separating L2 and L3 across glass wrap (`campus-100`, `f_013`)
    for z_band in (z_l1 + 0.04, z_l1 + 1.85, z_l2 + 1.65, z_l3 - 0.04):
        add_uv_box(bm, g_cu, g_cv, glass_w + 0.05, glass_w + 0.05, z_band - 0.05, z_band + 0.05, mat_idx=mat_frame)
    add_uv_box(bm, g_cu + sign_u * 0.02, g_cv + sign_v * 0.02, glass_w + 0.09, glass_w + 0.09,
               z_l2 - 0.14, z_l2 + 0.12, mat_idx=mat_wall)
    add_uv_box(bm, u_corner - sign_u * 0.24, v_corner - sign_v * 0.24, 0.48, 0.48,
               z_l1, z_l3 + 0.05, mat_idx=mat_wall)
    # Projecting top corner crown / cornice cap above L3 wrap & base sill shelf under L2
    add_uv_box(bm, cu + sign_u * 0.12, cv + sign_v * 0.12, cw + 0.28, cw + 0.28,
               z_l3, z_roof_top + 0.18, mat_idx=mat_wall)
    add_uv_box(bm, cu + sign_u * 0.08, cv + sign_v * 0.08, cw + 0.18, cw + 0.18,
               z_l1 - 0.16, z_l1 + 0.04, mat_idx=mat_wall)

    # Full-height cylindrical transition columns flanking corner wrap (on both +u/-u and +v/-v wings)
    col_u_on_ew = u_corner - sign_u * 0.04
    col_v_on_ew = v_corner - sign_v * (cw - 0.22)
    col_u_on_ns = u_corner - sign_u * (cw - 0.22)
    col_v_on_ns = v_corner - sign_v * 0.04
    for col_u, col_v in ((col_u_on_ew, col_v_on_ew), (col_u_on_ns, col_v_on_ns)):
        add_cylinder_uv(bm, col_u, col_v, 0.36, z_base, z_g0 + 0.55, segs=12, mat_idx=mat_wall)
        add_cylinder_uv(bm, col_u, col_v, 0.30, z_g0 + 0.52, z_l2 - 0.28, segs=14, mat_idx=mat_wall)
        add_cylinder_uv(bm, col_u, col_v, 0.38, z_l2 - 0.30, z_l2 + 0.02, segs=14, mat_idx=mat_teal)


def _add_entrance_portal(bm, face_dir, u_wall, v_wall, portal_w, open_w,
                         z_base, z_g0, z_g1, z_l1, z_l2, z_l3,
                         mat_wall, mat_brick, mat_teal, mat_glass, mat_frame, mat_plaque):
    """Build Block A peach-brick entrance portal with flanking turrets, cream jali, and upper stub columns."""
    (tu, tv), (nu, nv) = ((0.0, 1.0), (1.0, 0.0)) if face_dir == "+u" else ((-1.0, 0.0), (0.0, 1.0))

    def put_box(along_off, out_off, s_along, s_out, zb, zt, m_idx):
        cu = u_wall + along_off * tu + out_off * nu
        cv = v_wall + along_off * tv + out_off * nv
        su, sv = (s_out, s_along) if face_dir in ("+u", "-u") else (s_along, s_out)
        add_uv_box(bm, cu, cv, su, sv, zb, zt, mat_idx=m_idx)

    proj = 0.55
    recess_d = 2.65
    half_pw = 0.5 * portal_w
    half_ow = 0.5 * open_w
    pier_w = half_pw - half_ow
    open_top_z = z_l1 + 1.45

    for sgn in (-1.0, 1.0):
        pier_off = sgn * (half_ow + 0.5 * pier_w)
        put_box(pier_off, 0.5 * proj - 0.90, pier_w, proj + 1.80, z_base, z_l2 - 0.12, mat_brick)
        put_box(sgn * (half_ow + 0.18), 0.5 * proj - 0.15, 0.36, proj + 0.32, z_g0, open_top_z, mat_wall)
        put_box(sgn * (half_ow + 1.45), proj + 0.01, 0.64, 0.10, z_g0 + 0.65, z_l1 + 1.25, mat_glass)
        put_box(sgn * (half_ow + 1.45), proj + 0.03, 0.70, 0.06, z_g0 + 0.62, z_l1 + 1.28, mat_frame)
        put_box(sgn * (half_pw - 0.35), proj + 0.06, 0.50, 0.16, z_g0, z_l2 - 0.12, mat_brick)
        put_box(pier_off, proj + 0.03, pier_w + 0.02, 0.08, z_g1 + 1.35, z_g1 + 1.50, mat_teal)

        # Engaged cylindrical stone portal flanking turret on outer pier corner (G -> L2 top)
        t_u = u_wall + sgn * (half_pw + 0.12) * tu + (proj - 0.12) * nu
        t_v = v_wall + sgn * (half_pw + 0.12) * tv + (proj - 0.12) * nv
        add_cylinder_uv(bm, t_u, t_v, 0.54, z_base, z_g0 + 0.30, segs=14, mat_idx=mat_wall)
        add_cylinder_uv(bm, t_u, t_v, 0.46, z_g0 + 0.25, z_l2 - 0.25, segs=14, mat_idx=mat_wall)
        add_cylinder_uv(bm, t_u, t_v, 0.52, z_l2 - 0.28, z_l2 - 0.04, segs=14, mat_idx=mat_teal)

        # Upper stub columns aligned atop outer brick piers (clear of L3 windows #3/#5)
        sc_u = u_wall + sgn * (half_pw - 0.45) * tu + (proj - 0.14) * nu
        sc_v = v_wall + sgn * (half_pw - 0.45) * tv + (proj - 0.14) * nv
        add_cylinder_uv(bm, sc_u, sc_v, 0.24, z_l2 - 0.14, z_l3 - 0.10, segs=12, mat_idx=mat_wall)
        add_cylinder_uv(bm, sc_u, sc_v, 0.30, z_l2 + 0.70, z_l2 + 0.88, segs=12, mat_idx=mat_teal)

    # Peach-brick top header + projecting L2 portal cornice shelf
    put_box(0.0, 0.5 * proj - 0.70, portal_w, proj + 1.40, open_top_z, z_l2 - 0.12, mat_brick)
    put_box(0.0, 0.5 * proj + 0.08, portal_w + 0.36, proj + 0.30, z_l2 - 0.22, z_l2 - 0.04, mat_wall)

    # Deep recessed entrance vestibule
    put_box(0.0, -recess_d - 0.25, open_w + 0.8, 0.50, z_base, z_l2, mat_wall)
    put_box(0.0, -0.5 * recess_d, open_w + 0.4, recess_d + 0.1, z_base, z_g0 + 0.05, mat_wall)
    put_box(0.0, -0.5 * recess_d, open_w + 0.4, recess_d + 0.1, open_top_z - 0.15, open_top_z + 0.15, mat_wall)

    # Recessed glass entrance doors & upper atrium glass behind cream jali + teal geometric arch surround
    put_box(0.0, -recess_d + 0.04, open_w - 0.20, 0.12, z_g0 + 0.05, open_top_z - 0.10, mat_glass)
    put_box(0.0, -recess_d + 0.08, open_w - 0.10, 0.08, z_g0 + 3.16, z_g0 + 3.28, mat_frame)
    for mx in (-1.2, 0.0, 1.2):
        put_box(mx, -recess_d + 0.08, 0.08, 0.08, z_g0 + 0.05, open_top_z - 0.15, mat_frame)

    # Teal tile geometric arch surround framing inside vestibule opening + building 'A' plaque on North brick pier
    put_box(0.0, -0.08, open_w + 0.28, 0.24, open_top_z - 0.30, open_top_z + 0.02, mat_teal)
    for sgn in (-1.0, 1.0):
        put_box(sgn * (half_ow - 0.04), -0.08, 0.28, 0.24, z_g0, open_top_z, mat_teal)
    put_box(half_ow + 2.25, proj + 0.04, 0.52, 0.06, z_g0 + 2.55, z_g0 + 3.10, mat_plaque)

    # Transom header spanning opening + embedded circular/square crest plaque + signage beam
    put_box(0.0, -0.35, open_w + 0.25, 0.48, z_g0 + 3.16, z_g0 + 3.68, mat_wall)
    put_box(0.0, -0.10, 0.96, 0.18, z_g0 + 3.18, z_g0 + 4.02, mat_plaque)
    put_box(0.0, 0.18, open_w + 0.25, 0.42, z_g1 + 0.10, z_g1 + 0.55, mat_plaque)

    jz0, jz1 = z_l1 + 0.25, open_top_z - 0.25
    for k in range(6):
        jx = -half_ow + 0.35 + k * ((open_w - 0.70) / 5.0)
        put_box(jx, -0.18, 0.07, 0.12, jz0, jz1, mat_wall)
    for r in range(4):
        jz = jz0 + r * ((jz1 - jz0) / 3.0)
        put_box(0.0, -0.18, open_w - 0.65, 0.12, jz - 0.035, jz + 0.035, mat_wall)


def build_block_a(col, mats, terrain_plane, params=None):
    """Build Block A (FAST School of Management) + parented Dome, Landing, and Roof structures."""
    bm = bmesh.new()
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

    fp = params["footprint_uv"]
    uc, vc = fp["uc"], fp["vc"]
    su, sv = fp["su"], fp["sv"]
    u_min, u_max = uc - 0.5 * su, uc + 0.5 * su
    v_min, v_max = vc - 0.5 * sv, vc + 0.5 * sv

    bay = params["bay_layout"]
    h = params["heights_above_plinth_m"]
    z_g0 = terrain_z(*uv_to_xy(uc, vc), terrain_plane) + params["plinth_step_h_m"]
    z_base = z_g0 - 1.55

    z_g1 = z_g0 + h["g_h"]
    z_l1 = z_g1 + h["l1_h"]
    z_l2 = z_l1 + h["l2_h"]
    z_l3 = z_l2 + h["l3_h"]
    z_roof_wing = z_g0 + h["total_eave_h"]
    z_roof_pav = z_g0 + h["total_pavilion_eave_h"]

    cw = bay["corner_wrap_width_m"]
    pav_w = bay["center_pavilion_width_m"]
    n_wing_bays = bay["south_wing_bays"]
    wing_span_v = (0.5 * sv) - 0.5 * pav_w - cw
    wing_bay_v = wing_span_v / float(n_wing_bays)
    v_sw_center = v_min + cw + 0.5 * wing_span_v
    v_nw_center = v_max - cw - 0.5 * wing_span_v

    pav_l12_proj = bay["center_pavilion_l12_proj_m"]
    pav_l3_proj = bay["center_pavilion_l3_proj_m"]
    u_wing_east = u_max
    u_pav_l12 = u_max + pav_l12_proj
    u_pav_l3 = u_max + pav_l3_proj

    # 1. Main Structural Core Volume (stopped 3.15 m behind East/North facades so open colonnade & portal vestibules stay recessed!)
    core_u0, core_u1 = u_min + 0.65, u_wing_east - 3.15
    core_v0, core_v1 = v_min + cw, v_max - cw
    add_uv_box(bm, 0.5 * (core_u0 + core_u1), vc, core_u1 - core_u0, core_v1 - core_v0,
               z_base, z_roof_wing - 0.65, mat_idx=0)
    # Continuous ceiling/floor slabs over open colonnade & upper rooms between core_u1 and East facade
    for z_sl in (z_g1 - 0.20, z_l1 - 0.20, z_l2 - 0.20, z_l3 - 0.20):
        add_uv_box(bm, 0.5 * (core_u1 - 0.1 + u_wing_east - 0.2), vc, (u_wing_east - core_u1) + 0.2, core_v1 - core_v0,
                   z_sl, z_sl + 0.24, mat_idx=0)
    # West half brick base dado skirt (East colonnade dado handled per bay)
    add_uv_box(bm, 0.5 * (u_min + 0.1 + core_u1), vc, core_u1 - u_min, sv - 0.4, z_base, z_g0 + 0.22, mat_idx=1)
    add_uv_box(bm, uc - 0.1, vc, su - 1.2, sv - 1.2, z_roof_wing - 0.70, z_roof_wing - 0.55, mat_idx=9)

    # 2. All 4 Corner Wrap Volumes (L2+L3 Dark Glass Wraps + G/L1 Masonry + Corner Columns)
    _add_corner_wrap(bm, "SE", u_max, v_min, +1.0, -1.0, cw, z_base, z_g0, z_g1, z_l1, z_l2, z_l3, z_roof_wing, 0, 1, 2, 3, 4)
    _add_corner_wrap(bm, "NE", u_max, v_max, +1.0, +1.0, cw, z_base, z_g0, z_g1, z_l1, z_l2, z_l3, z_roof_wing, 0, 1, 2, 3, 4)
    _add_corner_wrap(bm, "SW", u_min, v_min, -1.0, -1.0, cw, z_base, z_g0, z_g1, z_l1, z_l2, z_l3, z_roof_wing, 0, 1, 2, 3, 4)
    _add_corner_wrap(bm, "NW", u_min, v_max, -1.0, +1.0, cw, z_base, z_g0, z_g1, z_l1, z_l2, z_l3, z_roof_wing, 0, 1, 2, 3, 4)

    # 3. East Facade Wings (South Wing = 7 open G bays; North Wing = 7 enclosed G bays)
    w_ori, h_ori = h["window_oriel_w"], h["window_oriel_h"]
    for is_south, w_vc in ((True, v_sw_center), (False, v_nw_center)):
        open_idx = list(range(n_wing_bays)) if is_south else []
        add_arched_arcade_wall(
            bm, "+u", u_wing_east, w_vc, wing_bay_v, wall_thick=0.72, corridor_depth=2.05,
            z0=z_g0, z1=z_g1, num_bays=n_wing_bays, arch_w=2.28, spring_h=3.05, crown_h=3.55,
            mat_wall=0, mat_brick=1, mat_frame=4, mat_glass=3, open_bays=open_idx,
        )
        add_trapezoidal_oriel_wall(
            bm, "+u", u_wing_east, w_vc, wing_bay_v, wall_thick=0.75,
            z0=z_g1, z1=z_l1, num_bays=n_wing_bays, win_w=w_ori, win_h=h_ori, win_sill=0.92,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=True, mat_teal=2, oriel_proj=0.28,
        )
        add_trapezoidal_oriel_wall(
            bm, "+u", u_wing_east, w_vc, wing_bay_v, wall_thick=0.75,
            z0=z_l1, z1=z_l2, num_bays=n_wing_bays, win_w=w_ori, win_h=h_ori, win_sill=0.98,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=True, mat_teal=2, oriel_proj=0.28,
        )
        u_wing_l3 = u_wing_east + 0.35
        add_uv_box(bm, u_wing_east + 0.18, w_vc, 0.72, wing_span_v, z_l2 - 0.14, z_l2 + 0.10, mat_idx=0)
        pier_offs = [-0.5 * wing_span_v + k * wing_bay_v for k in range(1, n_wing_bays)]
        add_corbel_brackets(bm, "+u", u_wing_east, w_vc, pier_offs, 0.0, 0.32, z_l2 - 0.14, 0.34, 0.24, mat_idx=0)
        add_projecting_box_window_wall(
            bm, "+u", u_wing_l3, w_vc, wing_bay_v, wall_thick=0.80,
            z0=z_l2, z1=z_l3, num_bays=n_wing_bays, win_w=2.12, win_h=h["l3_window_h"], win_sill=0.88,
            mat_wall=0, mat_frame=4, mat_glass=3, proj=0.18,
        )
        add_uv_box(bm, u_wing_east + 0.26, w_vc, 0.90, wing_span_v, z_l3, z_roof_wing, mat_idx=0)

    # 4. East Center Pavilion (`24.30 m` wide across v = [5.93, 30.23])
    # Side flanking core backing stops outside the central 4.4 m portal vestibule opening so vestibule remains deeply recessed
    for sgn in (-1.0, 1.0):
        add_uv_box(bm, u_wing_east - 1.55, vc + sgn * 7.25, 3.20, 9.80, z_base, z_l2, mat_idx=0)
    col_span = bay["center_pavilion_col_span_m"]
    for sgn in (-1.0, 1.0):
        cv_col = vc + sgn * 0.5 * col_span
        add_uv_box(bm, u_pav_l12 + 0.10, cv_col, 0.95, 0.95, z_base, z_g0 + 0.45, mat_idx=0)
        add_cylinder_uv(bm, u_pav_l12 + 0.12, cv_col, 0.42, z_g0 + 0.40, z_l2 - 0.34, segs=16, mat_idx=0)
        add_cylinder_uv(bm, u_pav_l12 + 0.12, cv_col, 0.52, z_l2 - 0.36, z_l2 + 0.02, segs=16, mat_idx=2)

    flank_bay_len = 3.10
    for sgn in (-1.0, 1.0):
        flank_vc = vc + sgn * (0.5 * 10.60 + flank_bay_len)
        open_pav_g = [0] if sgn < 0 else []
        add_arched_arcade_wall(
            bm, "+u", u_pav_l12, flank_vc, flank_bay_len, wall_thick=0.72, corridor_depth=2.05,
            z0=z_g0, z1=z_g1, num_bays=2, arch_w=2.15, spring_h=3.05, crown_h=3.55,
            mat_wall=0, mat_brick=1, mat_frame=4, mat_glass=3, open_bays=open_pav_g,
        )
        add_trapezoidal_oriel_wall(
            bm, "+u", u_pav_l12, flank_vc, flank_bay_len, wall_thick=0.75,
            z0=z_g1, z1=z_l1, num_bays=2, win_w=1.78, win_h=h_ori, win_sill=0.92,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=True, mat_teal=2, oriel_proj=0.26,
        )
        add_trapezoidal_oriel_wall(
            bm, "+u", u_pav_l12, flank_vc, flank_bay_len, wall_thick=0.75,
            z0=z_l1, z1=z_l2, num_bays=2, win_w=1.78, win_h=h_ori, win_sill=0.98,
            mat_wall=0, mat_frame=4, mat_glass=3, add_teal_band=True, mat_teal=2, oriel_proj=0.26,
        )

    _add_entrance_portal(
        bm, "+u", u_pav_l12, vc, bay["portal_outer_width_m"], bay["portal_opening_width_m"],
        z_base, z_g0, z_g1, z_l1, z_l2, z_l3,
        mat_wall=0, mat_brick=1, mat_teal=2, mat_glass=3, mat_frame=4, mat_plaque=8,
    )

    add_uv_box(bm, u_wing_east + 0.5 * pav_l3_proj - 0.6, vc, 1.2 + pav_l3_proj, pav_w + 0.20,
               z_l2 - 0.16, z_l2 + 0.12, mat_idx=0)
    corbel_offs = [-10.8, -8.4, -5.6, -2.4, 2.4, 5.6, 8.4, 10.8]
    add_corbel_brackets(bm, "+u", u_pav_l12, vc, corbel_offs, 0.0, 0.38, z_l2 - 0.16, 0.42, 0.30, mat_idx=0)
    pav_l3_bay = pav_w / 7.0
    pav_l3_widths = [1.85, 1.85, 1.92, 2.68, 1.92, 1.85, 1.85]
    pav_l3_panes = [2, 2, 2, 3, 2, 2, 2]
    add_projecting_box_window_wall(
        bm, "+u", u_pav_l3, vc, pav_l3_bay, wall_thick=0.85,
        z0=z_l2, z1=z_l3, num_bays=7, win_w=1.90, win_h=h["l3_window_h"], win_sill=0.88,
        mat_wall=0, mat_frame=4, mat_glass=3, proj=0.22,
        bay_win_widths=pav_l3_widths, panes_per_bay=pav_l3_panes,
    )
    add_uv_box(bm, u_pav_l3 + 0.08 - 0.45, vc, 1.15, pav_w + 0.36, z_l3, z_roof_pav, mat_idx=0)
    add_uv_box(bm, u_pav_l3 + 0.18, vc, 0.32, pav_w + 0.48, z_roof_pav - 0.28, z_roof_pav, mat_idx=0)

    # 5. North Facade (`+v`, v_max = 55.88): Corners + Flanking Bay + Tall Columns + North Portal + 5-Bay L3
    u_north_span = su - 2.0 * cw
    u_np_center = uc - 0.25
    n_pav_w = 16.50
    for sgn in (-1.0, 1.0):
        col_u = u_np_center + sgn * 0.5 * n_pav_w
        add_uv_box(bm, col_u, v_max + 0.35, 0.85, 0.85, z_base, z_g0 + 0.45, mat_idx=0)
        add_cylinder_uv(bm, col_u, v_max + 0.35, 0.36, z_g0 + 0.40, z_l2 - 0.30, segs=14, mat_idx=0)
        add_cylinder_uv(bm, col_u, v_max + 0.35, 0.44, z_l2 - 0.32, z_l2 + 0.02, segs=14, mat_idx=2)

    for flank_u, flank_len in (
        (0.5 * (u_min + cw + u_np_center - 0.5 * n_pav_w), (u_np_center - 0.5 * n_pav_w) - (u_min + cw)),
        (0.5 * (u_max - cw + u_np_center + 0.5 * n_pav_w), (u_max - cw) - (u_np_center + 0.5 * n_pav_w)),
    ):
        if flank_len > 2.0:
            add_recessed_window_wall(bm, "+v", flank_u, v_max, flank_len, 0.70, z_g0, z_g1, 1, 1.85, 2.25, 0.85, 0, 4, 3)
            add_trapezoidal_oriel_wall(bm, "+v", flank_u, v_max, flank_len, 0.70, z_g1, z_l1, 1, 1.65, h_ori, 0.90, 0, 4, 3, True, 2, 0.24)
            add_trapezoidal_oriel_wall(bm, "+v", flank_u, v_max, flank_len, 0.70, z_l1, z_l2, 1, 1.65, h_ori, 0.96, 0, 4, 3, True, 2, 0.24)
            add_projecting_box_window_wall(bm, "+v", flank_u, v_max + 0.22, flank_len, 0.75, z_l2, z_l3, 1, 1.85, h["l3_window_h"], 0.88, 0, 4, 3, proj=0.18)

    v_n_pav = v_max + 0.32
    # Backing core spans between corner wraps leaving only central 4.2m North vestibule open
    for b_u0, b_u1 in ((u_min + cw - 0.1, u_np_center - 2.25), (u_np_center + 2.25, u_max - cw + 0.1)):
        add_uv_box(bm, 0.5 * (b_u0 + b_u1), v_max - 1.60, b_u1 - b_u0, 3.20, z_base, z_l3, mat_idx=0)
    _add_entrance_portal(
        bm, "+v", u_np_center, v_n_pav, bay["north_portal_outer_width_m"], bay["north_portal_opening_width_m"],
        z_base, z_g0, z_g1, z_l1, z_l2, z_l3,
        mat_wall=0, mat_brick=1, mat_teal=2, mat_glass=3, mat_frame=4, mat_plaque=8,
    )
    for sgn in (-1.0, 1.0):
        f_u = u_np_center + sgn * (0.5 * bay["north_portal_outer_width_m"] + 1.85)
        add_recessed_window_wall(bm, "+v", f_u, v_n_pav, 3.60, 0.70, z_g0, z_g1, 1, 1.85, 2.25, 0.85, 0, 4, 3)
        add_trapezoidal_oriel_wall(bm, "+v", f_u, v_n_pav, 3.60, 0.70, z_g1, z_l1, 1, 1.65, h_ori, 0.90, 0, 4, 3, True, 2, 0.24)
        add_trapezoidal_oriel_wall(bm, "+v", f_u, v_n_pav, 3.60, 0.70, z_l1, z_l2, 1, 1.65, h_ori, 0.96, 0, 4, 3, True, 2, 0.24)

    add_uv_box(bm, u_np_center, v_max + 0.12, n_pav_w + 0.3, 1.15, z_l2 - 0.14, z_l2 + 0.12, mat_idx=0)
    add_projecting_box_window_wall(
        bm, "+v", u_np_center, v_max + 0.56, n_pav_w / 5.0, wall_thick=0.80,
        z0=z_l2, z1=z_l3, num_bays=5, win_w=1.80, win_h=h["l3_window_h"], win_sill=0.88,
        mat_wall=0, mat_frame=4, mat_glass=3, proj=0.20,
        bay_win_widths=[1.75, 1.45, 2.35, 1.45, 1.75], panes_per_bay=[2, 2, 3, 2, 2],
    )
    add_uv_box(bm, u_np_center, v_max + 0.22, n_pav_w + 0.4, 0.95, z_l3, z_roof_pav - 0.10, mat_idx=0)
    add_uv_box(bm, uc, v_max - 0.15, u_north_span, 0.85, z_l3, z_roof_wing, mat_idx=0)

    # 6. South Facade (`-v`) & West Facade (`-u`) — conservative traceable geometry matching floor datums
    add_recessed_window_wall(bm, "-v", uc, v_min, u_north_span / 5.0, 0.72, z_g0, z_g1, 5, 2.00, 2.25, 0.85, 0, 4, 3)
    add_trapezoidal_oriel_wall(bm, "-v", uc, v_min, u_north_span / 5.0, 0.72, z_g1, z_l1, 5, 1.75, h_ori, 0.92, 0, 4, 3, True, 2, 0.24)
    add_trapezoidal_oriel_wall(bm, "-v", uc, v_min, u_north_span / 5.0, 0.72, z_l1, z_l2, 5, 1.75, h_ori, 0.98, 0, 4, 3, True, 2, 0.24)
    add_projecting_box_window_wall(bm, "-v", uc, v_min - 0.25, u_north_span / 5.0, 0.78, z_l2, z_l3, 5, 1.95, h["l3_window_h"], 0.88, 0, 4, 3, proj=0.18)
    add_uv_box(bm, uc, v_min + 0.05, u_north_span, 0.85, z_l3, z_roof_wing, mat_idx=0)

    for w_vc_row, n_b, b_len in ((v_sw_center, 7, wing_bay_v), (vc, 7, pav_l3_bay), (v_nw_center, 7, wing_bay_v)):
        add_recessed_window_wall(bm, "-u", u_min, w_vc_row, b_len, 0.72, z_g0, z_g1, n_b, 1.85, 2.20, 0.88, 0, 4, 3)
        add_recessed_window_wall(bm, "-u", u_min, w_vc_row, b_len, 0.72, z_g1, z_l1, n_b, 1.80, h_ori, 0.92, 0, 4, 3)
        add_recessed_window_wall(bm, "-u", u_min, w_vc_row, b_len, 0.72, z_l1, z_l2, n_b, 1.80, h_ori, 0.98, 0, 4, 3)
        add_projecting_box_window_wall(bm, "-u", u_min - 0.18, w_vc_row, b_len, 0.75, z_l2, z_l3, n_b, 1.95, h["l3_window_h"], 0.88, 0, 4, 3, proj=0.16)
    add_uv_box(bm, u_min + 0.10, vc, 0.85, sv - 2.0 * cw, z_l3, z_roof_wing, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_main = finalize_bmesh_object(
        bm, "Block_A_FSM", col, mat_list,
        confidence="Measured",
        sources=params["sources"],
        notes="Phase 3.4 calibrated 21-bay + corner-wrap shell, open/enclosed G arcade, 3-facet oriels, proud L3 overhanging box bays & portals.",
    )

    # 7. Separate Editable Sub-Component: Block_A_East_Landing (Marble East Terrace + North Terrace)
    bm_land = bmesh.new()
    z_land_top = z_g0 - 0.08
    z_courtyard = z_g0 - 0.60  # 2.13 m
    land_u0, land_u1 = u_pav_l12, -115.60
    land_v0, land_v1 = 11.50, 24.70
    add_uv_box(bm_land, 0.5 * (land_u0 + land_u1), 0.5 * (land_v0 + land_v1),
               land_u1 - land_u0, land_v1 - land_v0, z_courtyard - 0.15, z_land_top, mat_idx=8)
    for st in range(1, 5):
        ext = st * 0.38
        zt = z_land_top - st * 0.13
        add_uv_box(bm_land, 0.5 * (land_u0 + land_u1 + ext), vc,
                   (land_u1 - land_u0) + ext, (land_v1 - land_v0) + 2.0 * ext,
                   z_courtyard - 0.15, zt, mat_idx=8)
    add_cylinder_uv(bm_land, -118.2, vc, 1.45, z_land_top - 0.02, z_land_top + 0.015, segs=8, mat_idx=9)
    for sgn in (-1.0, 1.0):
        add_uv_box(bm_land, -118.2, vc + sgn * 6.45, 4.8, 0.42, z_land_top, z_land_top + 0.35, mat_idx=1)

    z_n_ground = terrain_z(*uv_to_xy(u_np_center, v_max + 2.0), terrain_plane) + 0.08
    add_uv_box(bm_land, u_np_center, v_max + 1.8, 10.6, 3.6, z_n_ground - 0.25, z_land_top, mat_idx=8)
    for st in range(1, 6):
        ext = st * 0.36
        zt = z_land_top - st * ((z_land_top - z_n_ground) / 5.0)
        add_uv_box(bm_land, u_np_center, v_max + 1.8 + 0.5 * ext,
                   10.6 + 2.0 * ext, 3.6 + ext, z_n_ground - 0.25, zt, mat_idx=8)

    bmesh.ops.recalc_face_normals(bm_land, faces=bm_land.faces)
    obj_land = finalize_bmesh_object(
        bm_land, "Block_A_East_Landing", col, mat_list,
        confidence="Measured",
        sources=["VID-06 (tour_0w/f_022)", "VID-07 (f_003)", "IMG-OFF-03"],
        notes="Block A East marble terrace (4 wrap steps down to courtyard) & North 5-step entrance terrace.",
    )
    _parent_child(obj_land, obj_main)

    # 8. Separate Editable Sub-Component: Block_A_Dome (Central Dome + 4 Corner/Portal Domelets)
    bm_dome = bmesh.new()
    dm = params["dome"]
    add_block_a_dome(
        bm_dome, dm["center_u"], dm["center_v"], z_roof_pav - 0.18,
        radius=dm["radius_m"], drum_h=dm["drum_h_m"], cap_h=dm["cap_h_m"],
        mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=8,
    )
    for du, dv, dz, dr in (
        (u_max - 1.45, v_min + 1.45, z_roof_wing, 0.85),
        (u_max - 1.45, v_max - 1.45, z_roof_wing, 0.85),
        (u_pav_l12 + 0.43, vc - 5.42, z_l2 - 0.04, 0.50),
        (u_pav_l12 + 0.43, vc + 5.42, z_l2 - 0.04, 0.50),
    ):
        add_turquoise_dome(bm_dome, du, dv, dz, radius=dr, drum_h=dr * 0.45,
                           mat_drum=0, mat_dome=2, mat_glass=3, mat_trim=8, cap_h=dr * 0.85)
    bmesh.ops.recalc_face_normals(bm_dome, faces=bm_dome.faces)
    obj_dome = finalize_bmesh_object(
        bm_dome, "Block_A_Dome", col, mat_list,
        confidence="Measured",
        sources=["IMG-OFF-03 (fsm-photo-3)", "VID-07 (f_003)", "SfM-0w"],
        notes="Calibrated 12-sided windowed drum & diamond-lozenge dome + SE/NE/portal turquoise domelets.",
    )
    _parent_child(obj_dome, obj_main)

    # 9. Separate Editable Sub-Component: Block_A_Roof_Structures (Stairwell Penthouses, Tanks, ACs, PV)
    bm_roof = bmesh.new()
    z_deck = z_roof_wing - 0.55
    sw_u, sw_v = -146.5, -14.2
    add_uv_box(bm_roof, sw_u, sw_v, 5.2, 4.8, z_deck, z_deck + 0.90, mat_idx=0)
    for pu in (sw_u - 2.3, sw_u + 2.3):
        for pv in (sw_v - 2.1, sw_v + 2.1):
            add_uv_box(bm_roof, pu, pv, 0.38, 0.38, z_deck + 0.88, z_deck + 2.75, mat_idx=0)
    add_uv_box(bm_roof, sw_u, sw_v, 5.8, 5.4, z_deck + 2.75, z_deck + 3.10, mat_idx=0)
    add_uv_box(bm_roof, -147.0, 46.5, 4.8, 4.6, z_deck, z_deck + 2.65, mat_idx=0)
    add_uv_box(bm_roof, -144.5, vc, 5.4, 7.6, z_deck, z_deck + 2.20, mat_idx=0)

    for wt_v in (3.2, 5.8, 30.2, 32.8):
        add_uv_box(bm_roof, -135.2, wt_v, 2.2, 2.2, z_deck, z_deck + 0.55, mat_idx=6)
        add_cylinder_uv(bm_roof, -135.2, wt_v, 0.96, z_deck + 0.55, z_deck + 2.25, segs=12, mat_idx=7)

    for ac_u in (-122.9, -124.4):
        for v_start, v_end, count in ((-16.0, 4.5, 11), (8.0, 28.0, 9), (31.5, 52.0, 11)):
            if ac_u < -124.0 and v_start == 8.0:
                continue  # keep Center Pavilion inner row clear of Dome plinth
            step_v = (v_end - v_start) / max(1, count - 1)
            for k in range(count):
                add_uv_box(bm_roof, ac_u, v_start + k * step_v, 0.52, 0.92,
                           z_deck, z_deck + 1.05, mat_idx=6)

    add_solar_array(bm_roof, -143.0, -126.2, -11.5, 2.0, z_deck + 0.05,
                    row_spacing=2.3, panel_depth=1.55, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)
    add_solar_array(bm_roof, -143.0, -126.2, 34.5, 51.0, z_deck + 0.05,
                    row_spacing=2.3, panel_depth=1.55, tilt_deg=22, mat_pv=5, mat_steel=6, along_u=True)

    bmesh.ops.recalc_face_normals(bm_roof, faces=bm_roof.faces)
    obj_roof = finalize_bmesh_object(
        bm_roof, "Block_A_Roof_Structures", col, mat_list,
        confidence="Measured",
        sources=["VID-07 (f_003)", "VID-02 (drone_l93)", "IMG-OFF-03", "GIS-03"],
        notes="SW open stairwell penthouse, 4 elevated blue water tanks, East condenser rows, and S/N solar PV arrays.",
    )
    _parent_child(obj_roof, obj_main)

    return obj_main
