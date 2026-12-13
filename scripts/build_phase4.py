"""Phase 4 Block B Architectural Fidelity & Front Garden Reconstruction Builder ->
blend/FAST_Islamabad_Phase4_BlockB_Fidelity.blend.

Preserves Phase 3 Block A benchmark and campus context while rebuilding Block B (FAST School
of Engineering), the Block B Courtyard / EE Front Garden, and Block B-C connector bridge with
calibrated multi-view architectural fidelity.
"""
import os
import sys
import math
import bmesh
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.scene_utils import (
    reset_scene, get_or_create_collection, link_obj, set_confidence,
    create_extruded_polygon, create_box_uv, add_camera,
)
from core.gis_loader import (
    BASE_DIR, ROT_RAD, load_scene_data, load_campus_parameters,
    uv_to_xy, terrain_z, feature_ground_z,
)
from core.arch_materials import get_phase2_clay_materials
from build_blockout import build_terrain_mesh, build_polyline_ribbon, build_upright_wall, clip_pts_to_radius
from buildings.block_a_fsm import build_block_a
from buildings.block_b_fse import build_block_b
from buildings.block_c_d_computing import build_block_c, build_block_d_and_skybridges
from buildings.mosque_and_ancillary import (
    build_relocated_mosque, build_gates_carports_and_gazebos, build_sports_courts_and_fountain,
)
from environment.fsm_courtyard import build_fsm_courtyard
from environment.ee_courtyard import build_ee_courtyard


def _create_terrain_polygon(name, pts_2d, tp, z_bot_off, z_top_off, col, mat):
    """Create terrain-following prism so broad flat lawns never sink beneath sloped Terrain_Master."""
    pts = list(pts_2d)
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-4:
        pts.pop()
    bm = bmesh.new()
    bot_v = [bm.verts.new((x, y, terrain_z(x, y, tp) + z_bot_off)) for x, y in pts]
    top_v = [bm.verts.new((x, y, terrain_z(x, y, tp) + z_top_off)) for x, y in pts]
    n = len(pts)
    bm.faces.new(list(reversed(bot_v)))
    bm.faces.new(top_v)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot_v[i], bot_v[j], top_v[j], top_v[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    obj.data.materials.append(mat)
    return obj


def _setup_phase4_clay_lighting(scene, cam_col):
    """Balanced neutral daylight studio lighting for architectural geometry inspection."""
    world = bpy.data.worlds.new("Phase4_Neutral_World")
    scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (0.38, 0.42, 0.48, 1.0)
        bg.inputs[1].default_value = 0.78

    sun_data = bpy.data.lights.new("Phase4_Key_Sun", type='SUN')
    sun_data.energy = 2.05
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new("Phase4_Key_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(46.0), math.radians(18.0), math.radians(38.0))
    link_obj(sun_obj, cam_col)


def build_phase4_geometry(out_blend=None):
    scene = reset_scene()
    data = load_scene_data()
    params = load_campus_parameters()
    tp = data["terrain_plane"]
    feats = {ft["id"]: ft for ft in data["osm_features"]}
    mats = get_phase2_clay_materials()

    col_env = get_or_create_collection("01_Terrain_And_Roads")
    col_ext = get_or_create_collection("02_Exterior_Architecture")
    col_land = get_or_create_collection("03_Lawns_And_Sports")
    col_site = get_or_create_collection("04_Site_Structures")
    col_cam = get_or_create_collection("05_Cameras_And_Lights")

    # 1. Global Foundation: Calibrated DEM Terrain, Perimeter Wall, Roads, and Graded Plazas
    t_obj = build_terrain_mesh(col_env, tp)
    t_obj.data.materials[0] = mats["soil_ground"]

    campus_pts = feats[212033242]["local_pts"]
    w_obj = build_upright_wall("Campus_Perimeter_Wall", campus_pts, 0.40, params["site"]["perimeter_wall_height_m"], tp, col_site, mats["sandstone"])
    set_confidence(w_obj, "Verified", ["GIS-01", "VID-02"])

    for ft in data["osm_features"]:
        hw = ft["tags"].get("highway")
        if not hw:
            continue
        pts = clip_pts_to_radius(ft["local_pts"], 420.0)
        if len(pts) < 2:
            continue
        if hw in ("secondary", "tertiary"):
            obj = build_polyline_ribbon(f"Road_{ft['id']}", pts, 8.5, 0.04, 0.08, tp, col_env, mats["asphalt"])
        elif hw == "service":
            obj = build_polyline_ribbon(f"Service_{ft['id']}", pts, 5.2, 0.05, 0.08, tp, col_env, mats["asphalt"])
        elif hw in ("pedestrian", "path"):
            w = 4.6 if hw == "pedestrian" else 2.5
            obj = build_polyline_ribbon(f"Path_{ft['id']}", pts, w, 0.07, 0.08, tp, col_env, mats["paver_grey"])
        else:
            continue
        if obj:
            set_confidence(obj, "Verified", ["GIS-01"])

    np_z = terrain_z(*uv_to_xy(-60.0, 68.0), tp)
    np_obj = create_box_uv("North_Parking_Lot", -65.0, 69.0, 112.0, 24.0, np_z - 0.4, 0.48, ROT_RAD, col_env, mats["asphalt"])
    set_confidence(np_obj, "Estimated", ["VID-01", "GIS-01"])

    apron_z = terrain_z(*uv_to_xy(-130.0, 65.0), tp)
    ap_obj = create_box_uv("BlockA_North_Driveway_Apron", -130.0, 65.5, 44.0, 20.0, apron_z - 0.35, 0.42, ROT_RAD, col_env, mats["asphalt"])
    set_confidence(ap_obj, "Observed", ["VID-08 (tour_px1/f_001)", "VID-01 (drone_wm8/f_002)"])

    ep_pts = feats[1213959855]["local_pts"]
    ep_z = feature_ground_z(ep_pts, tp)
    ep_obj = create_extruded_polygon("East_Parking_Lot", ep_pts, ep_z - 0.5, 0.6, col_env, mats["asphalt"])
    set_confidence(ep_obj, "Verified", ["GIS-01", "VID-02"])

    plaza_z = params["site"]["east_plaza_graded_z_m"]
    plaza_pts = [uv_to_xy(-74.0, -86.0), uv_to_xy(66.0, -86.0), uv_to_xy(66.0, -45.0), uv_to_xy(-74.0, -45.0)]
    pl_obj = create_extruded_polygon("East_Campus_Graded_Plaza", plaza_pts, -2.5, plaza_z + 2.5, col_env, mats["paver_grey"])
    set_confidence(pl_obj, "Estimated_Calibrated", ["IMG-OFF-01", "VID-07 (f_004)"])

    # 2. Lawns & Sports Grounds (Lawn_EE is built by build_ee_courtyard with full courtyard grading)
    cs_pts = [uv_to_xy(-78.0, -43.0), uv_to_xy(-8.8, -43.0), uv_to_xy(-8.8, 42.0), uv_to_xy(-78.0, 42.0)]
    for fid, name, mat, z_off, override_pts in [
        (1213959862, "Lawn_CS", mats["grass"], 0.08, cs_pts),
        (1213959858, "Pitch_Cricket_Ground", mats["grass"], 0.06, None),
        (1213959859, "Court_Volleyball", mats["paver_grey"], 0.09, None),
        (1213959861, "Court_Cricket_Nets", mats["turf_green"], 0.10, None),
    ]:
        pts = override_pts if override_pts is not None else feats[fid]["local_pts"]
        obj = _create_terrain_polygon(name, pts, tp, -0.25, z_off, col_land, mat)
        set_confidence(obj, "Verified", ["GIS-01", "VID-01"])

    # 3. Exterior Architecture & Courtyards
    blds = params["buildings"]
    build_block_a(col_ext, mats, tp, blds["Block_A_FSM"])
    build_fsm_courtyard(col_ext, col_land, mats, tp, params["site"], blds["Block_A_FSM"])
    build_block_b(col_ext, mats, tp, blds["Block_B_FSE"])
    build_ee_courtyard(col_ext, col_land, mats, tp, params["site"]["ee_courtyard"], blds["Block_B_FSE"])
    build_block_c(col_ext, mats, tp, blds["Block_C_Computing"])
    build_block_d_and_skybridges(col_ext, mats, tp, blds["Block_D_Computing"])
    build_relocated_mosque(col_ext, mats, tp, blds["FAST_Mosque_Relocated"])
    build_gates_carports_and_gazebos(col_site, mats, tp)
    build_sports_courts_and_fountain(col_land, mats, tp, feats)

    # 4. Neutral Lighting & Verification Cameras (Phase 3 continuity + Phase 4 Block B inspection cameras)
    _setup_phase4_clay_lighting(scene, col_cam)
    add_camera("Cam_Ortho_Top", (0, 0, 320), (0, 0, 0), col_cam, ortho=True, ortho_scale=390.0)
    add_camera("Cam_Aerial_NW", (*uv_to_xy(-125, 148), 68), (*uv_to_xy(-30, -25), 8), col_cam, lens=28)
    add_camera("Cam_Aerial_NE", (*uv_to_xy(110, 110), 62), (*uv_to_xy(-25, -40), 10), col_cam, lens=28)
    add_camera("Cam_BlockA_Front", (*uv_to_xy(-84, 18.0), 4.0), (*uv_to_xy(-130, 18.0), 10.0), col_cam, lens=28)
    add_camera("Cam_BlockA_Oblique_NE", (*uv_to_xy(-70, 62.0), 12.0), (*uv_to_xy(-132, 18.0), 9.0), col_cam, lens=28)
    add_camera("Cam_BlockA_North", (*uv_to_xy(-114, 84.0), 8.0), (*uv_to_xy(-134, 48.0), 9.0), col_cam, lens=26)
    add_camera("Cam_BlockA_Courtyard_Eye", (*uv_to_xy(-85.0, 2.0), 3.4), (*uv_to_xy(-122, 20.0), 8.0), col_cam, lens=26)
    add_camera("Cam_BlockB_Courtyard", (*uv_to_xy(-94, -40.0), 4.2), (*uv_to_xy(-124, -65.0), 8.5), col_cam, lens=26)
    add_camera("Cam_BlockCD_Front", (*uv_to_xy(-10, 28.0), 18.0), (*uv_to_xy(-8, -68.0), 14.0), col_cam, lens=26)
    add_camera("Cam_BlockC_Cafeteria", (*uv_to_xy(-78, -42.0), 3.2), (*uv_to_xy(-36, -52.0), 3.0), col_cam, lens=26)

    # Dedicated Phase 4 Block B & Courtyard Cameras
    add_camera("Cam_BlockB_Front_Garden", (*uv_to_xy(-81.0, -35.0), 5.2), (*uv_to_xy(-118.0, -58.0), 6.5), col_cam, lens=24)
    add_camera("Cam_BlockB_Stair_North", (*uv_to_xy(-106.5, -28.0), 5.0), (*uv_to_xy(-122.5, -34.5), 7.5), col_cam, lens=28)
    add_camera("Cam_BlockB_Stair_East", (*uv_to_xy(-89.5, -48.0), 5.0), (*uv_to_xy(-92.8, -64.5), 7.5), col_cam, lens=28)
    add_camera("Cam_BlockB_Dome_Roof", (*uv_to_xy(-162.0, -98.0), 29.0), (*uv_to_xy(-120.0, -60.0), 12.0), col_cam, lens=28)
    add_camera("Cam_BlockB_West_South", (*uv_to_xy(-160.0, -96.0), 12.5), (*uv_to_xy(-130.0, -60.0), 9.0), col_cam, lens=26)
    add_camera("Cam_BlockB_BC_Bridge", (*uv_to_xy(-56.0, -38.0), 13.5), (*uv_to_xy(-78.0, -76.0), 9.0), col_cam, lens=28)

    scene.camera = bpy.data.objects["Cam_BlockB_Courtyard"]
    if out_blend is None:
        out_blend = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_Phase4_BlockB_Fidelity.blend")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("Saved:", out_blend)


if __name__ == "__main__":
    build_phase4_geometry()
