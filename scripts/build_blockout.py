"""Phase 2: True-Scale Campus Blockout Builder -> blend/FAST_Islamabad_01_Blockout.blend."""
import os
import sys
import math
import bpy
import bmesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.scene_utils import (
    reset_scene, get_or_create_collection, link_obj, set_confidence,
    make_simple_material, create_extruded_polygon, create_box_uv,
    setup_neutral_lighting, add_camera,
)
from core.gis_loader import (
    BASE_DIR, ROT_RAD, load_scene_data, uv_to_xy, xy_to_uv, terrain_z, feature_ground_z
)


def build_terrain_mesh(col, terrain_plane):
    """Create smooth macro-topography ground mesh covering campus + wide Islamabad H-11 horizon."""
    bm = bmesh.new()
    nx, ny = 64, 48
    u_min, u_max = -1800.0, 1800.0
    v_min, v_max = -1500.0, 2200.0
    verts_grid = []
    for j in range(ny + 1):
        v = v_min + (v_max - v_min) * j / ny
        row = []
        for i in range(nx + 1):
            u = u_min + (u_max - u_min) * i / nx
            x, y = uv_to_xy(u, v)
            z = terrain_z(x, y, terrain_plane)
            row.append(bm.verts.new((x, y, z)))
        verts_grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new([verts_grid[j][i], verts_grid[j][i+1], verts_grid[j+1][i+1], verts_grid[j+1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Terrain_Campus_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Terrain_Campus", mesh)
    link_obj(obj, col)
    mat = make_simple_material("Mat_Blockout_Ground", (0.48, 0.46, 0.42), roughness=0.95)
    obj.data.materials.append(mat)
    set_confidence(obj, "Estimated", ["GIS-02"], "Smoothed Copernicus/SRTM DEM macro slope")
    return obj


def clip_pts_to_radius(pts_2d, max_r=450.0):
    """Subdivide & keep road points inside max_r so distant roads sit over terrain."""
    res = []
    for p in pts_2d:
        if math.hypot(p[0], p[1]) <= max_r:
            res.append(p)
    return res


def build_upright_wall(name, pts_2d, thickness, height, terrain_plane, col, mat):
    """Build clean vertical wall segments from polyline."""
    bm = bmesh.new()
    ht = thickness * 0.5
    for i in range(len(pts_2d) - 1):
        p0, p1 = pts_2d[i], pts_2d[i+1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 0.1:
            continue
        nx, ny = -dy / L * ht, dx / L * ht
        z0 = terrain_z(p0[0], p0[1], terrain_plane) - 0.3
        z1 = terrain_z(p1[0], p1[1], terrain_plane) - 0.3
        b0 = bm.verts.new((p0[0] + nx, p0[1] + ny, z0))
        b1 = bm.verts.new((p0[0] - nx, p0[1] - ny, z0))
        b2 = bm.verts.new((p1[0] - nx, p1[1] - ny, z1))
        b3 = bm.verts.new((p1[0] + nx, p1[1] + ny, z1))
        t0 = bm.verts.new((p0[0] + nx, p0[1] + ny, z0 + height))
        t1 = bm.verts.new((p0[0] - nx, p0[1] - ny, z0 + height))
        t2 = bm.verts.new((p1[0] - nx, p1[1] - ny, z1 + height))
        t3 = bm.verts.new((p1[0] + nx, p1[1] + ny, z1 + height))
        bm.faces.new([b0, b3, b2, b1])
        bm.faces.new([t0, t1, t2, t3])
        bm.faces.new([b0, b1, t1, t0])
        bm.faces.new([b1, b2, t2, t1])
        bm.faces.new([b2, b3, t3, t2])
        bm.faces.new([b3, b0, t0, t3])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    obj.data.materials.append(mat)
    return obj


def build_polyline_ribbon(name, pts_2d, width, z_offset, height, terrain_plane, col, mat):
    """Extrude a 2D polyline into a flat ribbon following terrain height without degenerate zero-area faces."""
    if len(pts_2d) < 2:
        return None
    # Deduplicate consecutive near-identical vertices to avoid zero-length edges
    clean_pts = [pts_2d[0]]
    for p in pts_2d[1:]:
        if math.hypot(p[0] - clean_pts[-1][0], p[1] - clean_pts[-1][1]) >= 0.08:
            clean_pts.append(p)
    if len(clean_pts) < 2:
        return None
    pts_2d = clean_pts
    bm = bmesh.new()
    hw = width * 0.5
    left_v = []
    right_v = []
    for idx, p in enumerate(pts_2d):
        if idx == 0:
            dx, dy = pts_2d[1][0] - p[0], pts_2d[1][1] - p[1]
        elif idx == len(pts_2d) - 1:
            dx, dy = p[0] - pts_2d[-2][0], p[1] - pts_2d[-2][1]
        else:
            dx, dy = pts_2d[idx+1][0] - pts_2d[idx-1][0], pts_2d[idx+1][1] - pts_2d[idx-1][1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        z = terrain_z(p[0], p[1], terrain_plane) + z_offset
        left_v.append(bm.verts.new((p[0] + nx * hw, p[1] + ny * hw, z)))
        right_v.append(bm.verts.new((p[0] - nx * hw, p[1] - ny * hw, z)))
    for i in range(len(pts_2d) - 1):
        bm.faces.new([left_v[i], right_v[i], right_v[i+1], left_v[i+1]])
    if height > 0.0:
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=height)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    obj.data.materials.append(mat)
    return obj


def build_blockout():
    scene = reset_scene()
    data = load_scene_data()
    tp = data["terrain_plane"]
    feats = {ft["id"]: ft for ft in data["osm_features"]}

    col_env = get_or_create_collection("01_Terrain_And_Roads")
    col_bld = get_or_create_collection("02_Buildings_Blockout")
    col_land = get_or_create_collection("03_Lawns_And_Sports")
    col_site = get_or_create_collection("04_Site_Structures")
    col_cam = get_or_create_collection("05_Cameras_And_Lights")

    # Neutral blockout materials
    m_sandstone = make_simple_material("Mat_Blk_Sandstone", (0.76, 0.70, 0.60), roughness=0.8)
    m_white = make_simple_material("Mat_Blk_White", (0.86, 0.85, 0.82), roughness=0.75)
    m_dome = make_simple_material("Mat_Blk_Dome", (0.08, 0.56, 0.56), roughness=0.4)
    m_mosque = make_simple_material("Mat_Blk_Mosque", (0.82, 0.78, 0.68), roughness=0.8)
    m_lawn = make_simple_material("Mat_Blk_Lawn", (0.22, 0.46, 0.18), roughness=0.9)
    m_court = make_simple_material("Mat_Blk_Court", (0.28, 0.42, 0.58), roughness=0.7)
    m_turf = make_simple_material("Mat_Blk_Turf", (0.14, 0.42, 0.20), roughness=0.85)
    m_road = make_simple_material("Mat_Blk_Asphalt", (0.22, 0.22, 0.24), roughness=0.85)
    m_path = make_simple_material("Mat_Blk_Paver", (0.58, 0.54, 0.50), roughness=0.85)
    m_solar = make_simple_material("Mat_Blk_Solar", (0.06, 0.25, 0.38), roughness=0.35)
    m_water = make_simple_material("Mat_Blk_Water", (0.08, 0.42, 0.55), roughness=0.15)
    m_wall = make_simple_material("Mat_Blk_Wall", (0.52, 0.48, 0.44), roughness=0.9)

    build_terrain_mesh(col_env, tp)

    # Campus perimeter wall (WAY 212033242)
    campus_pts = feats[212033242]["local_pts"]
    w_obj = build_upright_wall("Campus_Perimeter_Wall", campus_pts, 0.40, 2.4, tp, col_site, m_wall)
    set_confidence(w_obj, "Verified", ["GIS-01", "VID-02"], "Campus boundary wall")

    # Surrounding roads and internal pathways
    for ft in data["osm_features"]:
        t = ft["tags"]
        hw = t.get("highway")
        if not hw:
            continue
        pts = clip_pts_to_radius(ft["local_pts"], 420.0)
        if len(pts) < 2:
            continue
        if hw in ("secondary", "tertiary"):
            obj = build_polyline_ribbon(f"Road_{ft['id']}", pts, 8.5, 0.04, 0.08, tp, col_env, m_road)
        elif hw == "service":
            obj = build_polyline_ribbon(f"Service_{ft['id']}", pts, 5.2, 0.05, 0.08, tp, col_env, m_road)
        elif hw in ("pedestrian", "path"):
            w = 4.5 if hw == "pedestrian" else 2.4
            obj = build_polyline_ribbon(f"Path_{ft['id']}", pts, w, 0.07, 0.08, tp, col_env, m_path)
        else:
            continue
        if obj:
            set_confidence(obj, "Verified", ["GIS-01"])

    # North Main Parking Lot (between v=+38 and v=+72, u=-120 to -10)
    np_z = terrain_z(*uv_to_xy(-60.0, 55.0), tp)
    np_obj = create_box_uv("North_Parking_Lot", -65.0, 56.0, 110.0, 34.0, np_z - 0.4, 0.48, ROT_RAD, col_env, m_road)
    set_confidence(np_obj, "Estimated", ["VID-01", "GIS-01"])

    # East Parking pad (WAY 1213959855)
    ep_pts = feats[1213959855]["local_pts"]
    ep_z = feature_ground_z(ep_pts, tp)
    ep_obj = create_extruded_polygon("East_Parking_Lot", ep_pts, ep_z - 0.5, 0.6, col_env, m_road)
    set_confidence(ep_obj, "Verified", ["GIS-01", "VID-02"])

    # Lawns & Sports Pitches (trim CS Lawn north edge to v=+36 to clear solar carports as seen in drone_wm8)
    cs_pts = []
    for x, y in feats[1213959862]["local_pts"]:
        u, v = xy_to_uv(x, y)
        if v > 36.0:
            v = 36.0
        cs_pts.append(uv_to_xy(u, v))
    lawn_specs = [
        (1213959862, "Lawn_CS", m_lawn, 0.12, cs_pts),
        (1213959864, "Lawn_FSM", m_lawn, 0.35, None),
        (1213959863, "Lawn_EE", m_lawn, 0.35, None),
        (1213959858, "Pitch_Cricket_Ground", m_lawn, 0.10, None),
        (979951492, "Court_Basketball", m_court, 0.15, None),
        (979951493, "Court_Tennis", m_path, 0.15, None),
        (1213959859, "Court_Volleyball", m_path, 0.15, None),
        (1213959860, "Court_Futsal", m_turf, 0.16, None),
        (1213959861, "Court_Cricket_Nets", m_turf, 0.16, None),
    ]
    for fid, name, mat, h, override_pts in lawn_specs:
        pts = override_pts if override_pts is not None else feats[fid]["local_pts"]
        gz = feature_ground_z(pts, tp)
        obj = create_extruded_polygon(name, pts, gz - 0.2, h + 0.2, col_land, mat)
        set_confidence(obj, "Verified", ["GIS-01", "IMG-OFF-07", "VID-01"])

    # FSM Fountain Plaza blockout (centered in FSM Lawn ~ u=-98, v=+14? Wait: check FSM Lawn bounds!)
    # FSM Lawn u=[-108.9, -88.6], v=[-21.1, +54.8]. Block A front portal is centered along Block A v ~ +18!
    fz = terrain_z(*uv_to_xy(-99.0, 17.0), tp)
    f_plaza = create_box_uv("FSM_Fountain_Plaza", -99.0, 17.0, 12.0, 12.0, fz, 0.25, ROT_RAD, col_land, m_path)
    f_basin = create_box_uv("FSM_Fountain_Basin", -99.0, 17.0, 5.5, 5.5, fz + 0.25, 0.45, ROT_RAD, col_land, m_water)
    set_confidence(f_plaza, "Estimated", ["VID-06", "IMG-OFF-04"])

    # --- BUILDINGS ---
    # 1. Block A: FAST School of Management (WAY 979951495)
    ba_pts = feats[979951495]["local_pts"]
    ba_z = feature_ground_z(ba_pts, tp)
    ba_obj = create_extruded_polygon("Block_A_FSM_Mass", ba_pts, ba_z - 1.5, 15.5 + 1.5, col_bld, m_sandstone)
    set_confidence(ba_obj, "Verified", ["GIS-01", "IMG-OFF-03", "IMG-OFF-04"], "Footprint verified; height 15.5m estimated (3 floors + plinth)")
    # Block A central dome drum + dome
    bx_d, by_d = uv_to_xy(-136.5, 17.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=4.6, depth=3.8, location=(bx_d, by_d, ba_z + 15.5 + 1.9))
    drum_a = bpy.context.active_object; drum_a.name = "Block_A_Dome_Drum"
    link_obj(drum_a, col_bld); drum_a.data.materials.append(m_sandstone)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=4.4, location=(bx_d, by_d, ba_z + 19.3))
    dome_a = bpy.context.active_object; dome_a.name = "Block_A_Dome"
    link_obj(dome_a, col_bld); dome_a.data.materials.append(m_dome)

    # 2. Block B: FAST School of Engineering (WAY 979951496)
    bb_pts = feats[979951496]["local_pts"]
    bb_z = feature_ground_z(bb_pts, tp)
    bb_obj = create_extruded_polygon("Block_B_FSE_Mass", bb_pts, bb_z - 1.5, 14.5 + 1.5, col_bld, m_sandstone)
    set_confidence(bb_obj, "Verified", ["GIS-01", "IMG-OFF-05", "VID-02"])
    # Block B 2nd turquoise dome at courtyard elbow (u=-134, v=-70)
    bx_b, by_b = uv_to_xy(-134.0, -70.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=3.5, depth=3.2, location=(bx_b, by_b, bb_z + 14.5 + 1.6))
    drum_b = bpy.context.active_object; drum_b.name = "Block_B_Dome_Drum"
    link_obj(drum_b, col_bld); drum_b.data.materials.append(m_sandstone)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=3.3, location=(bx_b, by_b, bb_z + 17.7))
    dome_b = bpy.context.active_object; dome_b.name = "Block_B_Dome"
    link_obj(dome_b, col_bld); dome_b.data.materials.append(m_dome)

    # 3. Block C: FAST School of Computing West (WAY 1213959846)
    # Use CS Lawn datum + 0.5m plaza offset so north face opens cleanly onto red-brick plaza
    bc_pts = feats[1213959846]["local_pts"]
    bc_z = terrain_z(*uv_to_xy(-40.0, -55.0), tp)
    # Stepped massing: lower 3 levels full depth (27.8m), upper 5 levels slightly set back (~23.5m)
    bc_lower = create_extruded_polygon("Block_C_Lower_L0_L2", bc_pts, bc_z - 2.0, 12.5 + 2.0, col_bld, m_white)
    bc_upper = create_box_uv("Block_C_Upper_L3_L7", -40.8, -70.6, 62.5, 24.0, bc_z + 12.5, 19.0, ROT_RAD, col_bld, m_white)
    # Red brick plaza in front of Block C (v = -55 to -46)
    bc_plaza = create_box_uv("Block_C_Front_Plaza", -40.8, -50.5, 64.0, 9.0, bc_z - 0.5, 0.7, ROT_RAD, col_land, make_simple_material("Mat_Blk_RedBrick", (0.58, 0.25, 0.22), 0.85))
    set_confidence(bc_lower, "Verified", ["GIS-01", "VID-01", "IMG-OFF-06"])
    set_confidence(bc_upper, "Estimated", ["VID-01", "IMG-OFF-01"])

    # 4. Block D: New East Computing Wing (~2025, replacing former Warehouse + old Mosque site, skybridges to Block C)
    bd_pts = data["synthesized"]["block_d_pts"]
    bd_z = terrain_z(*uv_to_xy(30.0, -55.0), tp)
    bd_lower = create_extruded_polygon("Block_D_Lower_L0_L2", bd_pts, bd_z - 2.0, 12.5 + 2.0, col_bld, m_white)
    bd_upper = create_box_uv("Block_D_Upper_L3_L7", 29.75, -70.0, 62.5, 24.0, bd_z + 12.5, 19.0, ROT_RAD, col_bld, m_white)
    skybridge = create_box_uv("Block_CD_Skybridge_Core", -5.5, -68.0, 8.2, 8.0, bd_z + 8.0, 18.0, ROT_RAD, col_bld, m_white)
    set_confidence(bd_lower, "Estimated", ["IMG-OFF-01", "IMG-OFF-02", "VID-03", "VID-05"], "2025 east expansion wing replacing former Warehouse+Mosque")
    set_confidence(bd_upper, "Estimated", ["IMG-OFF-01", "IMG-OFF-02", "VID-03"])

    # 5. Relocated FAST Mosque (North of Basketball & Tennis courts toward A.K. Brohi Road)
    mq_pts = data["synthesized"]["mosque_new_pts"]
    mq_z = feature_ground_z(mq_pts, tp)
    mq_obj = create_extruded_polygon("FAST_Mosque_Mass", mq_pts, mq_z - 1.0, 6.2 + 1.0, col_bld, m_mosque)
    set_confidence(mq_obj, "Estimated", ["VID-03", "User_Correction"], "Relocated north of basketball/tennis courts toward A.K. Brohi Rd")

    # 6. East Gatehouse (near SE corner of Cricket Ground / East Parking)
    eg_z = terrain_z(*uv_to_xy(145.0, 15.0), tp)
    eg_obj = create_box_uv("East_Gatehouse_Mass", 142.0, 12.0, 8.5, 7.0, eg_z - 0.5, 6.2, ROT_RAD, col_site, m_mosque)
    set_confidence(eg_obj, "Estimated", ["VID-02"])

    # 7. Main Gatehouse & 3 Solar Carports (North Parking)
    mg_z = terrain_z(*uv_to_xy(-82.5, 92.0), tp)
    mg_obj = create_box_uv("Main_Gatehouse", -82.5, 92.0, 5.5, 5.5, mg_z - 0.5, 3.8, ROT_RAD, col_site, m_white)
    set_confidence(mg_obj, "Estimated", ["VID-01", "VID-03"])

    for idx, (cu_c, cv_c, w_c) in enumerate([(-48.0, 63.0, 56.0), (-50.0, 54.0, 52.0), (-52.0, 45.0, 48.0)], start=1):
        cz = terrain_z(*uv_to_xy(cu_c, cv_c), tp)
        cp = create_box_uv(f"Solar_Carport_{idx}", cu_c, cv_c, w_c, 5.2, cz + 2.8, 0.35, ROT_RAD, col_site, m_solar)
        set_confidence(cp, "Estimated", ["VID-01", "VID-04"])

    # 8. Three Octagonal Gazebos (2 near CS Lawn East, 1 North of Basketball/Tennis)
    for idx, (gu, gv) in enumerate([(-6.0, -45.0), (14.0, -34.0), (0.0, 74.0)], start=1):
        gx, gy = uv_to_xy(gu, gv)
        gz = terrain_z(gx, gy, tp)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=3.0, depth=3.4, location=(gx, gy, gz + 1.7))
        gz_obj = bpy.context.active_object; gz_obj.name = f"Gazebo_{idx}"
        link_obj(gz_obj, col_site); gz_obj.data.materials.append(m_turf)
        set_confidence(gz_obj, "Estimated", ["IMG-OFF-01", "IMG-OFF-07", "VID-04"])

    # --- CAMERAS & LIGHTING ---
    setup_neutral_lighting(scene, col_cam)
    cam_ortho = add_camera("Cam_Ortho_Top", (0, 0, 320), (0, 0, 0), col_cam, ortho=True, ortho_scale=390.0)
    add_camera("Cam_Aerial_NW", (*uv_to_xy(-130, 155), 78), (*uv_to_xy(-30, -25), 8), col_cam, lens=28)
    add_camera("Cam_Aerial_NE", (*uv_to_xy(115, 115), 68), (*uv_to_xy(-35, -35), 8), col_cam, lens=30)
    add_camera("Cam_Ground_FSM", (*uv_to_xy(-72, 22), 3.0), (*uv_to_xy(-135, 15), 9), col_cam, lens=26)
    add_camera("Cam_Ground_CS", (*uv_to_xy(-55, 25), 2.5), (*uv_to_xy(-10, -68), 14), col_cam, lens=26)

    scene.camera = cam_ortho
    blend_out = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_01_Blockout.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print("Saved:", blend_out)

    # Render blockout review views
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 640
    scene.cycles.samples = 12
    render_dir = os.path.join(BASE_DIR, "renders", "blockout")
    for cname, fname in [
        ("Cam_Ortho_Top", "ortho_top.png"),
        ("Cam_Aerial_NW", "aerial_nw.png"),
        ("Cam_Aerial_NE", "aerial_ne.png"),
        ("Cam_Ground_FSM", "ground_fsm.png"),
        ("Cam_Ground_CS", "ground_cs.png"),
    ]:
        scene.camera = bpy.data.objects[cname]
        scene.render.filepath = os.path.join(render_dir, fname)
        bpy.ops.render.render(write_still=True)
        print("Rendered:", fname)


if __name__ == "__main__":
    build_blockout()
