"""Phase 3: Complete Exterior Architectural Reconstruction -> blend/FAST_Islamabad_02_Exterior.blend."""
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
    create_extruded_polygon, create_box_uv, setup_neutral_lighting, add_camera,
)
from core.gis_loader import (
    BASE_DIR, ROT_RAD, load_scene_data, uv_to_xy, xy_to_uv, terrain_z, feature_ground_z
)
from core.arch_materials import get_campus_materials
from build_blockout import build_terrain_mesh, build_polyline_ribbon, build_upright_wall, clip_pts_to_radius
from buildings.block_a_fsm import build_block_a
from buildings.block_b_fse import build_block_b
from buildings.block_c_d_computing import build_block_c, build_block_d_and_skybridges
from buildings.mosque_and_ancillary import (
    build_relocated_mosque, build_gates_carports_and_gazebos, build_sports_courts_and_fountain
)


def build_exterior():
    scene = reset_scene()
    data = load_scene_data()
    tp = data["terrain_plane"]
    feats = {ft["id"]: ft for ft in data["osm_features"]}
    mats = get_campus_materials()

    col_env = get_or_create_collection("01_Terrain_And_Roads")
    col_ext = get_or_create_collection("02_Exterior_Architecture")
    col_land = get_or_create_collection("03_Lawns_And_Sports")
    col_site = get_or_create_collection("04_Site_Structures")
    col_cam = get_or_create_collection("05_Cameras_And_Lights")

    # 1. Terrain, Roads, Parking & Perimeter Wall
    t_obj = build_terrain_mesh(col_env, tp)
    t_obj.data.materials[0] = mats["soil_ground"]

    campus_pts = feats[212033242]["local_pts"]
    w_obj = build_upright_wall("Campus_Perimeter_Wall", campus_pts, 0.40, 2.4, tp, col_site, mats["sandstone"])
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

    from core.gis_loader import load_campus_parameters
    params = load_campus_parameters()

    np_z = terrain_z(*uv_to_xy(-60.0, 68.0), tp)
    np_obj = create_box_uv("North_Parking_Lot", -65.0, 69.0, 112.0, 24.0, np_z - 0.4, 0.48, ROT_RAD, col_env, mats["asphalt"])
    set_confidence(np_obj, "Estimated", ["VID-01", "GIS-01"])

    ep_pts = feats[1213959855]["local_pts"]
    ep_z = feature_ground_z(ep_pts, tp)
    ep_obj = create_extruded_polygon("East_Parking_Lot", ep_pts, ep_z - 0.5, 0.6, col_env, mats["asphalt"])
    set_confidence(ep_obj, "Verified", ["GIS-01", "VID-02"])

    plaza_z = params["site"]["east_plaza_graded_z_m"]
    plaza_pts = [uv_to_xy(-74.0, -86.0), uv_to_xy(66.0, -86.0), uv_to_xy(66.0, -45.0), uv_to_xy(-74.0, -45.0)]
    pl_obj = create_extruded_polygon("East_Campus_Graded_Plaza", plaza_pts, -2.5, plaza_z + 2.5, col_env, mats["paver_grey"])
    set_confidence(pl_obj, "Estimated_Calibrated", ["IMG-OFF-01", "VID-07 (f_004)"])

    # 2. Lawns & Sports Grounds (CS Lawn spans v=[-43, +42] south of shifted North Parking)
    cs_pts = [
        uv_to_xy(-78.0, -43.0),
        uv_to_xy(-8.8, -43.0),
        uv_to_xy(-8.8, 42.0),
        uv_to_xy(-78.0, 42.0),
    ]
    for fid, name, mat, h, override_pts in [
        (1213959862, "Lawn_CS", mats["grass"], 0.10, cs_pts),
        (1213959864, "Lawn_FSM", mats["grass"], 0.28, None),
        (1213959863, "Lawn_EE", mats["grass"], 0.28, None),
        (1213959858, "Pitch_Cricket_Ground", mats["grass"], 0.09, None),
        (1213959859, "Court_Volleyball", mats["paver_grey"], 0.10, None),
        (1213959861, "Court_Cricket_Nets", mats["turf_green"], 0.12, None),
    ]:
        pts = override_pts if override_pts is not None else feats[fid]["local_pts"]
        gz = feature_ground_z(pts, tp)
        obj = create_extruded_polygon(name, pts, gz - 0.2, h + 0.2, col_land, mat)
        set_confidence(obj, "Verified", ["GIS-01", "VID-01"])

    # 3. Detailed Exterior Architecture (Blocks A, B, C, D, Mosque, Site Structures)
    blds = params["buildings"]
    build_block_a(col_ext, mats, tp, blds["Block_A_FSM"])
    build_block_b(col_ext, mats, tp, blds["Block_B_FSE"])
    build_block_c(col_ext, mats, tp, blds["Block_C_Computing"])
    build_block_d_and_skybridges(col_ext, mats, tp, blds["Block_D_Computing"])
    build_relocated_mosque(col_ext, mats, tp, blds["FAST_Mosque_Relocated"])
    build_gates_carports_and_gazebos(col_site, mats, tp)
    build_sports_courts_and_fountain(col_land, mats, tp, feats)

    # 4. Lighting & Verification Cameras
    setup_neutral_lighting(scene, col_cam)
    add_camera("Cam_Ortho_Top", (0, 0, 320), (0, 0, 0), col_cam, ortho=True, ortho_scale=390.0)
    add_camera("Cam_Aerial_NW", (*uv_to_xy(-125, 148), 68), (*uv_to_xy(-30, -25), 8), col_cam, lens=28)
    add_camera("Cam_Aerial_NE", (*uv_to_xy(110, 110), 62), (*uv_to_xy(-25, -40), 10), col_cam, lens=28)
    add_camera("Cam_BlockA_Front", (*uv_to_xy(-84, 18.0), 4.0), (*uv_to_xy(-130, 18.0), 10.0), col_cam, lens=28)
    add_camera("Cam_BlockB_Courtyard", (*uv_to_xy(-86, -32.0), 4.5), (*uv_to_xy(-122, -62.0), 9.0), col_cam, lens=28)
    add_camera("Cam_BlockCD_Front", (*uv_to_xy(-10, 28.0), 18.0), (*uv_to_xy(-8, -68.0), 14.0), col_cam, lens=26)

    scene.camera = bpy.data.objects["Cam_Aerial_NW"]
    blend_out = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_02_Exterior.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print("Saved:", blend_out)

    # Render Phase 3 exterior verification views
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 750
    scene.cycles.samples = 16
    render_dir = os.path.join(BASE_DIR, "renders", "exterior")
    for cname, fname in [
        ("Cam_Ortho_Top", "ortho_top.png"),
        ("Cam_Aerial_NW", "aerial_nw.png"),
        ("Cam_Aerial_NE", "aerial_ne.png"),
        ("Cam_BlockA_Front", "block_a_front.png"),
        ("Cam_BlockB_Courtyard", "block_b_courtyard.png"),
        ("Cam_BlockCD_Front", "block_cd_front.png"),
    ]:
        scene.camera = bpy.data.objects[cname]
        scene.render.filepath = os.path.join(render_dir, fname)
        bpy.ops.render.render(write_still=True)
        print("Rendered:", fname)


if __name__ == "__main__":
    build_exterior()
