"""Phase 4: Documented Public Interior Reconstruction for FAST-NUCES Islamabad."""
import math
import bmesh
import bpy
from core.gis_loader import terrain_z, uv_to_xy
from core.scene_utils import get_or_create_collection, link_obj, set_confidence
from core.arch_primitives import add_uv_box, add_cylinder_uv, finalize_bmesh_object


def _add_area_light(name, cu, cv, z_ceil, size_x, size_y, energy, col):
    ld = bpy.data.lights.new(name=name, type='AREA')
    ld.shape = 'RECTANGLE'
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = (1.0, 0.97, 0.92)
    lo = bpy.data.objects.new(name, ld)
    x, y = uv_to_xy(cu, cv)
    lo.location = (x, y, z_ceil - 0.08)
    lo.rotation_euler = (0.0, 0.0, 0.0)
    link_obj(lo, col)
    return lo


def _add_drop_ceiling_grid(bm, cu, cv, su, sv, z_ceil, mat_ceil, mat_led):
    """Add 60x60cm style drop-ceiling slab with recessed square LED troffer lights."""
    add_uv_box(bm, cu, cv, su, sv, z_ceil, z_ceil + 0.15, mat_idx=mat_ceil)
    nx = max(2, int(su / 4.2))
    ny = max(2, int(sv / 4.2))
    for i in range(nx):
        lu = (cu - su * 0.5) + (i + 0.5) * (su / nx)
        for j in range(ny):
            lv = (cv - sv * 0.5) + (j + 0.5) * (sv / ny)
            add_uv_box(bm, lu, lv, 0.75, 0.75, z_ceil - 0.03, z_ceil + 0.01, mat_idx=mat_led)


def _add_table_and_chairs(bm, tu, tv, z_floor, mat_table, mat_chair, mat_metal):
    """Add a cafeteria/study square table with 4 chairs."""
    add_uv_box(bm, tu, tv, 1.15, 1.15, z_floor + 0.72, z_floor + 0.76, mat_idx=mat_table)
    add_uv_box(bm, tu, tv, 0.10, 0.10, z_floor, z_floor + 0.72, mat_idx=mat_metal)
    add_uv_box(bm, tu, tv, 0.60, 0.60, z_floor, z_floor + 0.03, mat_idx=mat_metal)
    for du, dv in ((-0.75, 0), (0.75, 0), (0, -0.75), (0, 0.75)):
        cu, cv = tu + du, tv + dv
        add_uv_box(bm, cu, cv, 0.42, 0.42, z_floor + 0.42, z_floor + 0.46, mat_idx=mat_chair)
        # Backrest facing outward from table
        bu = cu + (0.19 if du > 0 else (-0.19 if du < 0 else 0))
        bv = cv + (0.19 if dv > 0 else (-0.19 if dv < 0 else 0))
        bw_u = 0.05 if du != 0 else 0.40
        bw_v = 0.05 if dv != 0 else 0.40
        add_uv_box(bm, bu, bv, bw_u, bw_v, z_floor + 0.46, z_floor + 0.84, mat_idx=mat_chair)
        for lu in (-0.16, 0.16):
            for lv in (-0.16, 0.16):
                add_uv_box(bm, cu + lu, cv + lv, 0.04, 0.04, z_floor, z_floor + 0.42, mat_idx=mat_metal)


def build_all_interiors(parent_col, mats, terrain_plane):
    """Build all documented publicly accessible interior spaces in separate toggleable collections."""
    # Ensure emissive LED panel material exists
    if "Mat_Interior_LED" in bpy.data.materials:
        mat_led = bpy.data.materials["Mat_Interior_LED"]
    else:
        mat_led = bpy.data.materials.new("Mat_Interior_LED")
        mat_led.use_nodes = True
        bsdf = next(n for n in mat_led.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = (0.98, 0.98, 0.95, 1.0)
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = (1.0, 0.98, 0.92, 1.0)
            bsdf.inputs['Emission Strength'].default_value = 3.5

    mat_list = [
        mats["comp_white"],     # 0 walls / drop ceiling
        mats["paver_grey"],     # 1 light floor tile
        mats["wood_warm"],      # 2 wood desks / reception / doors
        mats["chair_red"],      # 3 red cafe & library chairs
        mats["frame_dark"],     # 4 dark frames / dark desk fascia
        mats["glass_clear"],    # 5 interior glass partitions
        mats["steel"],          # 6 metal legs / counters / railings
        mats["court_blue"],     # 7 blue study tables
        mats["sandstone"],      # 8 warm cream dado/walls
        mats["turf_green"],     # 9 indoor planter foliage
        mat_led,                # 10 ceiling LED panels
    ]

    # --- 1. Block A Lobby & Auditorium (inside Block A u=[-150,-122], v=[-18,+54]) ---
    col_a = get_or_create_collection("Interior_BlockA_Lobby_Auditorium", parent_col)
    ba_z = terrain_z(*uv_to_xy(-136.45, 18.1), terrain_plane) + 0.35 + 0.95
    bm_a = bmesh.new()
    # Lobby hall behind East main portal (u=[-142, -122], v=[11, 25], h=3.6m)
    add_uv_box(bm_a, -132.0, 18.0, 19.0, 13.0, ba_z - 0.1, ba_z, mat_idx=1)
    _add_drop_ceiling_grid(bm_a, -132.0, 18.0, 19.0, 13.0, ba_z + 3.4, 0, 10)
    # Corridor walls + wood office doors + burgundy overhead sign band (tour_wk/f_014, f_015)
    add_uv_box(bm_a, -132.0, 11.4, 19.0, 0.25, ba_z, ba_z + 3.4, mat_idx=8)
    add_uv_box(bm_a, -132.0, 24.6, 19.0, 0.25, ba_z, ba_z + 3.4, mat_idx=8)
    add_uv_box(bm_a, -126.0, 18.0, 0.18, 12.6, ba_z + 2.4, ba_z + 3.2, mat_idx=3)  # burgundy overhead fascia
    add_uv_box(bm_a, -126.0, 14.0, 0.15, 4.0, ba_z, ba_z + 2.4, mat_idx=5)
    add_uv_box(bm_a, -126.0, 22.0, 0.15, 4.0, ba_z, ba_z + 2.4, mat_idx=5)
    for du in (-130.0, -134.5, -139.0):
        add_uv_box(bm_a, du, 11.6, 1.3, 0.1, ba_z, ba_z + 2.3, mat_idx=2)
        add_uv_box(bm_a, du, 24.4, 1.3, 0.1, ba_z, ba_z + 2.3, mat_idx=2)
    # White cylindrical lobby planters (tour_wk/f_015)
    for pv in (12.8, 14.2, 21.8, 23.2):
        add_cylinder_uv(bm_a, -127.2, pv, 0.32, ba_z, ba_z + 0.55, segs=10, mat_idx=0)
        add_cylinder_uv(bm_a, -127.2, pv, 0.45, ba_z + 0.55, ba_z + 1.15, segs=10, mat_idx=9)

    # Campus Auditorium (South wing inside Block A/B u=[-149, -124], v=[-16, +4], tour_wk/f_017, f_018)
    aud_u, aud_v = -136.5, -6.0
    add_uv_box(bm_a, aud_u, aud_v, 22.0, 18.0, ba_z - 0.15, ba_z, mat_idx=1)
    _add_drop_ceiling_grid(bm_a, aud_u, aud_v, 22.0, 18.0, ba_z + 4.8, 0, 10)
    # Stage dais on North end (v=+2.0) + 8 stepped tiers descending toward stage
    add_uv_box(bm_a, aud_u, aud_v + 7.2, 16.0, 3.2, ba_z, ba_z + 0.75, mat_idx=2)
    for r in range(8):
        rv = aud_v + 3.5 - r * 1.45
        rz = ba_z + r * 0.22
        add_uv_box(bm_a, aud_u, rv, 18.0, 1.45, ba_z, rz, mat_idx=8)
        # 2 banks of continuous wood lecture desks & folding chairs with center aisle
        for side_u in (-4.8, 4.8):
            add_uv_box(bm_a, aud_u + side_u, rv + 0.35, 7.2, 0.48, rz + 0.72, rz + 0.76, mat_idx=2)
            for seat in range(6):
                su = aud_u + side_u - 2.8 + seat * 1.12
                add_uv_box(bm_a, su, rv - 0.2, 0.52, 0.45, rz + 0.42, rz + 0.46, mat_idx=8)
                add_uv_box(bm_a, su, rv - 0.42, 0.50, 0.08, rz + 0.46, rz + 0.92, mat_idx=8)

    finalize_bmesh_object(bm_a, "Interior_BlockA_Lobby_And_Auditorium", col_a, mat_list,
                          confidence="Estimated", sources=["VID-03 (f_014..f_018)"],
                          notes="Representative placement inside verified Block A shell")
    _add_area_light("Light_Lobby_1", -131.0, 18.0, ba_z + 3.35, 8.0, 8.0, 1800.0, col_a)
    _add_area_light("Light_Auditorium_1", aud_u, aud_v, ba_z + 4.75, 14.0, 12.0, 4200.0, col_a)

    # --- 2. Block C B1 Basement Cafeteria (u=[-68, -14], v=[-80, -58], campus-9, teacher-1, f_028) ---
    col_cafe = get_or_create_collection("Interior_BlockC_B1_Cafeteria", parent_col)
    bc_z = terrain_z(*uv_to_xy(-40.8, -55.0), terrain_plane) + 0.25 - 3.55
    bm_c = bmesh.new()
    add_uv_box(bm_c, -41.0, -69.0, 52.0, 20.0, bc_z - 0.15, bc_z, mat_idx=1)
    _add_drop_ceiling_grid(bm_c, -41.0, -69.0, 52.0, 20.0, bc_z + 3.4, 0, 10)
    # Service counter & menu boards along South wall (v=-78, campus-9.webp)
    add_uv_box(bm_c, -41.0, -77.2, 34.0, 1.1, bc_z, bc_z + 1.05, mat_idx=6)
    add_uv_box(bm_c, -41.0, -78.4, 34.0, 0.12, bc_z + 2.1, bc_z + 2.9, mat_idx=4)  # menu board strip
    # Glass front partition & double doors on West/North side (tour_wk/f_028)
    add_uv_box(bm_c, -66.5, -69.0, 0.15, 18.0, bc_z, bc_z + 3.4, mat_idx=5)
    # 7x3 grid of cafeteria dining tables & red plastic chairs (teacher-1.webp, f_028.jpg)
    for tx in range(7):
        for ty in range(3):
            _add_table_and_chairs(bm_c, -60.0 + tx * 5.8, -73.0 + ty * 4.5, bc_z, 0, 3, 6)

    finalize_bmesh_object(bm_c, "Interior_BlockC_Cafeteria", col_cafe, mat_list,
                          confidence="Estimated", sources=["IMG-OFF-INT (campus-9, teacher-1)", "VID-03 (f_028)"],
                          notes="Representative B1 cafeteria hall inside Block C shell")
    _add_area_light("Light_Cafeteria_1", -52.0, -69.0, bc_z + 3.35, 18.0, 14.0, 4800.0, col_cafe)
    _add_area_light("Light_Cafeteria_2", -30.0, -69.0, bc_z + 3.35, 18.0, 14.0, 4800.0, col_cafe)

    # --- 3. H.U. Beg Central Library (Block C Level 3 u=[-68, -14], v=[-79, -58], campus-3.webp, students-4.webp) ---
    col_lib = get_or_create_collection("Interior_BlockCD_HU_Beg_Library", parent_col)
    lib_z = terrain_z(*uv_to_xy(-40.8, -55.0), terrain_plane) + 0.25 + 11.45  # Level 3 floor
    bm_l = bmesh.new()
    add_uv_box(bm_l, -41.0, -68.5, 52.0, 20.0, lib_z - 0.12, lib_z, mat_idx=1)
    _add_drop_ceiling_grid(bm_l, -41.0, -68.5, 52.0, 20.0, lib_z + 3.4, 0, 10)
    # Iconic "H.U. BEG LIBRARY" central wood & white reception counter (campus-3.webp)
    add_uv_box(bm_l, -41.0, -63.5, 5.2, 1.4, lib_z, lib_z + 1.12, mat_idx=2)
    add_uv_box(bm_l, -41.0, -63.5, 5.4, 1.5, lib_z + 1.12, lib_z + 1.20, mat_idx=0)
    add_uv_box(bm_l, -41.0, -62.75, 4.6, 0.08, lib_z + 0.45, lib_z + 0.85, mat_idx=4)
    # Bookstack rows on East side + Group Discussion glass pod with blue study tables on West side (students-4.webp)
    for row in range(6):
        add_uv_box(bm_l, -31.0 + row * 2.8, -70.0, 0.7, 11.0, lib_z, lib_z + 2.2, mat_idx=2)
    # Glass discussion room pod
    add_uv_box(bm_l, -55.0, -64.0, 12.0, 0.12, lib_z, lib_z + 3.4, mat_idx=5)
    add_uv_box(bm_l, -49.0, -69.5, 0.12, 11.0, lib_z, lib_z + 3.4, mat_idx=5)
    for tx in range(3):
        for ty in range(2):
            _add_table_and_chairs(bm_l, -62.0 + tx * 4.5, -72.0 + ty * 4.5, lib_z, 7, 2, 6)

    finalize_bmesh_object(bm_l, "Interior_HU_Beg_Library", col_lib, mat_list,
                          confidence="Estimated", sources=["IMG-OFF-INT (campus-3, students-4)"],
                          notes="Representative H.U. Beg Central Library layout inside Block C shell")
    _add_area_light("Light_Library_1", -41.0, -68.5, lib_z + 3.35, 24.0, 14.0, 5200.0, col_lib)
    _add_area_light("Light_Library_2", -58.0, -68.5, lib_z + 3.35, 14.0, 14.0, 3200.0, col_lib)

    # --- 4. Block D Top-Floor Open Veranda & Panoramic Elevator Lobby (tour_wk/f_034, e_015, elev_nx) ---
    col_ver = get_or_create_collection("Interior_BlockD_Veranda_Elevator", parent_col)
    bd_z = terrain_z(*uv_to_xy(29.75, -55.0), terrain_plane) + 0.20 + 0.8 + 6.4  # Level 2 open loggia terrace
    bm_v = bmesh.new()
    add_uv_box(bm_v, 29.75, -56.4, 38.0, 2.8, bd_z - 0.1, bd_z + 0.05, mat_idx=1)
    for tx in range(5):
        _add_table_and_chairs(bm_v, 16.0 + tx * 6.5, -56.4, bd_z + 0.05, 0, 3, 6)
    finalize_bmesh_object(bm_v, "Interior_BlockD_Veranda_Seating", col_ver, mat_list,
                          confidence="Estimated", sources=["VID-03 (f_034, e_015)", "VID-05"])

    # --- 5. East Underground / Covered Parking Garage (WAY 1213959855, campus-7.webp) ---
    col_pk = get_or_create_collection("Interior_East_Covered_Parking", parent_col)
    pk_z = terrain_z(*uv_to_xy(138.0, 0.0), terrain_plane) - 0.5
    bm_p = bmesh.new()
    add_uv_box(bm_p, 127.0, -72.0, 70.0, 34.0, pk_z - 3.6, pk_z - 3.4, mat_idx=1)
    for cu_p in range(96, 160, 8):
        for cv_p in (-84, -76, -68, -60):
            add_uv_box(bm_p, cu_p, cv_p, 0.65, 0.65, pk_z - 3.4, pk_z - 0.4, mat_idx=8)
            add_uv_box(bm_p, cu_p, cv_p, 0.68, 0.68, pk_z - 3.4, pk_z - 2.3, mat_idx=9)
    finalize_bmesh_object(bm_p, "Interior_East_Covered_Parking", col_pk, mat_list,
                          confidence="Estimated", sources=["GIS-01", "IMG-OFF-INT (campus-7)"])
