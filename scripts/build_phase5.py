"""Phase 5 Block C High-Fidelity Architectural & CS Lawn Reconstruction Builder ->
blend/FAST_Islamabad_Phase5_BlockC_Fidelity.blend (or --out path).

Preserves Phase 3 Block A & Phase 4 Block B / Block D / campus context while rebuilding
Block C (FAST School of Computing) across modular assemblies (Block_C_Computing,
Block_C_Terraces_Canopies, Block_C_Roof_Structures, Block_C_BC_Bridge) and its
exterior environment (Block_C_North_Plaza, Lawn_CS, CS_Lawn_Foliage).
"""
import argparse
import math
import os
import sys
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
from buildings.block_c_computing import build_block_c_modular
from buildings.block_c_d_computing import build_block_d_and_skybridges
from buildings.mosque_and_ancillary import (
    build_relocated_mosque, build_gates_carports_and_gazebos, build_sports_courts_and_fountain,
)
from environment.fsm_courtyard import build_fsm_courtyard
from environment.ee_courtyard import build_ee_courtyard
from environment.cs_lawn_and_plaza import build_cs_lawn_and_plaza


def _create_terrain_polygon(name, pts_2d, tp, z_bot_off, z_top_off, col, mat):
    """Create terrain-following prism so broad lawns never sink beneath sloped Terrain_Master."""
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


def _setup_phase5_clay_lighting(scene, cam_col):
    """Balanced neutral daylight studio lighting matching Phase 4 benchmark."""
    world = bpy.data.worlds.new("Phase5_Neutral_World")
    scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (0.38, 0.42, 0.48, 1.0)
        bg.inputs[1].default_value = 0.78

    sun_data = bpy.data.lights.new("Phase5_Key_Sun", type='SUN')
    sun_data.energy = 2.05
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new("Phase5_Key_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(46.0), math.radians(18.0), math.radians(38.0))
    link_obj(sun_obj, cam_col)


def build_phase5_geometry(out_blend=None):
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

    # 2. Lawns & Sports Grounds (Lawn_EE -> build_ee_courtyard; Lawn_CS -> build_cs_lawn_and_plaza)
    for fid, name, mat, z_off in [
        (1213959858, "Pitch_Cricket_Ground", mats["grass"], 0.06),
        (1213959859, "Court_Volleyball", mats["paver_grey"], 0.09),
        (1213959861, "Court_Cricket_Nets", mats["turf_green"], 0.10),
    ]:
        pts = feats[fid]["local_pts"]
        obj = _create_terrain_polygon(name, pts, tp, -0.25, z_off, col_land, mat)
        set_confidence(obj, "Verified", ["GIS-01", "VID-01"])

    # 3. Exterior Architecture & Courtyards
    blds = params["buildings"]
    build_block_a(col_ext, mats, tp, blds["Block_A_FSM"])
    build_fsm_courtyard(col_ext, col_land, mats, tp, params["site"], blds["Block_A_FSM"])
    build_block_b(col_ext, mats, tp, blds["Block_B_FSE"])
    build_ee_courtyard(col_ext, col_land, mats, tp, params["site"]["ee_courtyard"], blds["Block_B_FSE"])
    build_block_c_modular(col_ext, mats, tp, blds["Block_C_Computing"])
    build_cs_lawn_and_plaza(col_ext, col_land, mats, tp, params["site"]["cs_lawn"], blds["Block_C_Computing"])
    build_block_d_and_skybridges(col_ext, mats, tp, blds["Block_D_Computing"])
    build_relocated_mosque(col_ext, mats, tp, blds["FAST_Mosque_Relocated"])
    build_gates_carports_and_gazebos(col_site, mats, tp)
    build_sports_courts_and_fountain(col_land, mats, tp, feats)

    # 4. Neutral Lighting & Verification Cameras (Phase 3/4 Continuity + Phase 5 Block C & CS Lawn)
    _setup_phase5_clay_lighting(scene, col_cam)
    add_camera("Cam_Ortho_Top", (0, 0, 320), (0, 0, 0), col_cam, ortho=True, ortho_scale=390.0)
    add_camera("Cam_Aerial_NW", (*uv_to_xy(-125, 148), 68), (*uv_to_xy(-30, -25), 8), col_cam, lens=28)
    add_camera("Cam_Aerial_NE", (*uv_to_xy(110, 110), 62), (*uv_to_xy(-25, -40), 10), col_cam, lens=28)
    add_camera("Cam_BlockA_Front", (*uv_to_xy(-84, 18.0), 4.0), (*uv_to_xy(-130, 18.0), 10.0), col_cam, lens=28)
    add_camera("Cam_BlockA_Oblique_NE", (*uv_to_xy(-70, 62.0), 12.0), (*uv_to_xy(-132, 18.0), 9.0), col_cam, lens=28)
    add_camera("Cam_BlockA_North", (*uv_to_xy(-114, 84.0), 8.0), (*uv_to_xy(-134, 48.0), 9.0), col_cam, lens=26)
    add_camera("Cam_BlockA_Courtyard_Eye", (*uv_to_xy(-85.0, 2.0), 3.4), (*uv_to_xy(-122, 20.0), 8.0), col_cam, lens=26)
    add_camera("Cam_BlockB_Courtyard", (*uv_to_xy(-94, -40.0), 4.2), (*uv_to_xy(-124, -65.0), 8.5), col_cam, lens=26)
    add_camera("Cam_BlockCD_Front", (*uv_to_xy(-10, 28.0), 18.0), (*uv_to_xy(-8, -68.0), 14.0), col_cam, lens=26)

    # Phase 4 benchmark camera continuity
    add_camera("Cam_BlockB_Front_Garden", (*uv_to_xy(-81.0, -35.0), 5.2), (*uv_to_xy(-118.0, -58.0), 6.5), col_cam, lens=24)
    add_camera("Cam_BlockB_BC_Bridge", (*uv_to_xy(-56.0, -38.0), 13.5), (*uv_to_xy(-78.0, -76.0), 9.0), col_cam, lens=28)

    # Dedicated Phase 5 Block C & CS Lawn Cameras
    add_camera("Cam_BlockC_North", (*uv_to_xy(-40.8, 12.0), 14.0), (*uv_to_xy(-40.8, -55.0), 16.5), col_cam, lens=28)
    add_camera("Cam_BlockC_NW", (*uv_to_xy(-86.0, -8.0), 18.0), (*uv_to_xy(-44.0, -58.0), 15.0), col_cam, lens=26)
    add_camera("Cam_BlockC_NE", (*uv_to_xy(14.0, 2.0), 18.0), (*uv_to_xy(-38.0, -60.0), 15.5), col_cam, lens=26)
    add_camera("Cam_BlockC_East_Iso", (*uv_to_xy(26.0, -48.0), 22.0), (*uv_to_xy(-30.0, -68.0), 16.0), col_cam, lens=28)
    add_camera("Cam_BlockC_West_Bridge", (*uv_to_xy(-86.0, -38.0), 8.0), (*uv_to_xy(-74.0, -68.0), 11.0), col_cam, lens=26)
    add_camera("Cam_BlockC_Cafeteria", (*uv_to_xy(-75.0, -45.5), 4.2), (*uv_to_xy(-26.0, -52.5), 5.0), col_cam, lens=24)
    add_camera("Cam_BlockC_Trusses_L2L3", (*uv_to_xy(-58.0, -36.0), 6.2), (*uv_to_xy(-44.0, -54.0), 9.5), col_cam, lens=28)
    add_camera("Cam_BlockC_Roof_Skylights", (*uv_to_xy(-12.0, -18.0), 54.0), (*uv_to_xy(-41.0, -68.0), 34.0), col_cam, lens=32)
    add_camera("Cam_CS_Lawn_Banyan", (*uv_to_xy(-78.5, -42.0), 4.2), (*uv_to_xy(-38.0, -24.0), 4.8), col_cam, lens=24)

    scene.camera = bpy.data.objects["Cam_BlockC_NW"]
    if out_blend is None:
        out_blend = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_Phase5_BlockC_Fidelity.blend")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("Saved:", out_blend)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    build_phase5_geometry(out_blend=args.out)
