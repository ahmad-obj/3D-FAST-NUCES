"""Phase 3 + Phase 4 Pipeline: Save corrected FAST_Islamabad_02_Exterior.blend and FAST_Islamabad_03_Exterior_Interior.blend."""
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.scene_utils import (
    reset_scene, get_or_create_collection, set_confidence,
    create_extruded_polygon, create_box_uv, setup_neutral_lighting, add_camera,
)
from core.gis_loader import (
    BASE_DIR, ROT_RAD, load_scene_data, uv_to_xy, terrain_z, feature_ground_z
)
from core.arch_materials import get_campus_materials
from build_blockout import build_terrain_mesh, build_polyline_ribbon, build_upright_wall, clip_pts_to_radius
from buildings.block_a_fsm import build_block_a
from buildings.block_b_fse import build_block_b
from buildings.block_c_d_computing import build_block_c, build_block_d_and_skybridges
from buildings.mosque_and_ancillary import (
    build_relocated_mosque, build_gates_carports_and_gazebos, build_sports_courts_and_fountain
)
from interiors.campus_interiors import build_all_interiors


def build_exterior_and_interiors():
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

    # Terrain, Roads, Parking & Perimeter Wall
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

    np_z = terrain_z(*uv_to_xy(-60.0, 55.0), tp)
    np_obj = create_box_uv("North_Parking_Lot", -65.0, 56.0, 110.0, 34.0, np_z - 0.4, 0.48, ROT_RAD, col_env, mats["asphalt"])
    set_confidence(np_obj, "Estimated", ["VID-01", "GIS-01"])

    ep_pts = feats[1213959855]["local_pts"]
    ep_z = feature_ground_z(ep_pts, tp)
    ep_obj = create_extruded_polygon("East_Parking_Lot", ep_pts, ep_z - 0.5, 0.6, col_env, mats["asphalt"])
    set_confidence(ep_obj, "Verified", ["GIS-01", "VID-02"])

    # Lawns & Sports Grounds
    cs_pts = [
        uv_to_xy(-78.0, -43.0),
        uv_to_xy(-8.8, -43.0),
        uv_to_xy(-8.8, 36.0),
        uv_to_xy(-78.0, 36.0),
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

    # Detailed Exterior Architecture
    build_block_a(col_ext, mats, tp)
    build_block_b(col_ext, mats, tp)
    build_block_c(col_ext, mats, tp)
    build_block_d_and_skybridges(col_ext, mats, tp)
    build_relocated_mosque(col_ext, mats, tp)
    build_gates_carports_and_gazebos(col_site, mats, tp)
    build_sports_courts_and_fountain(col_land, mats, tp, feats)

    setup_neutral_lighting(scene, col_cam)
    add_camera("Cam_Ortho_Top", (0, 0, 320), (0, 0, 0), col_cam, ortho=True, ortho_scale=390.0)
    add_camera("Cam_Aerial_NW", (*uv_to_xy(-125, 148), 68), (*uv_to_xy(-30, -25), 8), col_cam, lens=28)
    add_camera("Cam_Aerial_NE", (*uv_to_xy(110, 110), 62), (*uv_to_xy(-25, -40), 10), col_cam, lens=28)
    add_camera("Cam_BlockA_Front", (*uv_to_xy(-84, 18.0), 4.0), (*uv_to_xy(-130, 18.0), 10.0), col_cam, lens=28)
    add_camera("Cam_BlockB_Courtyard", (*uv_to_xy(-86, -32.0), 4.5), (*uv_to_xy(-115, -62.0), 9.0), col_cam, lens=28)
    add_camera("Cam_BlockCD_Front", (*uv_to_xy(-10, 28.0), 18.0), (*uv_to_xy(-8, -68.0), 14.0), col_cam, lens=26)

    # Save corrected Phase 3 checkpoint
    scene.camera = bpy.data.objects["Cam_Aerial_NW"]
    ext_blend = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_02_Exterior.blend")
    bpy.ops.wm.save_as_mainfile(filepath=ext_blend)
    print("Saved corrected Phase 3:", ext_blend)

    scene.render.resolution_x = 1120
    scene.render.resolution_y = 700
    scene.cycles.samples = 14
    ext_dir = os.path.join(BASE_DIR, "renders", "exterior")
    for cname, fname in [
        ("Cam_Aerial_NW", "aerial_nw.png"),
        ("Cam_BlockA_Front", "block_a_front.png"),
        ("Cam_BlockB_Courtyard", "block_b_courtyard.png"),
        ("Cam_BlockCD_Front", "block_cd_front.png"),
    ]:
        scene.camera = bpy.data.objects[cname]
        scene.render.filepath = os.path.join(ext_dir, fname)
        bpy.ops.render.render(write_still=True)

    # --- Phase 4: Build Toggleable Public Interiors ---
    col_int = get_or_create_collection("06_Interiors")
    build_all_interiors(col_int, mats, tp)

    # Interior Cameras
    ba_z = terrain_z(*uv_to_xy(-136.45, 18.1), tp) + 0.35 + 0.95
    bc_z = terrain_z(*uv_to_xy(-40.8, -55.0), tp) + 0.25 - 3.4
    lib_z = terrain_z(*uv_to_xy(-40.8, -55.0), tp) + 0.25 + 11.45

    add_camera("Cam_Int_Lobby", (*uv_to_xy(-123.5, 18.0), ba_z + 1.65), (*uv_to_xy(-138.0, 18.0), ba_z + 1.55), col_cam, lens=24)
    add_camera("Cam_Int_Auditorium", (*uv_to_xy(-136.5, -13.5), ba_z + 3.2), (*uv_to_xy(-136.5, 1.5), ba_z + 1.2), col_cam, lens=22)
    add_camera("Cam_Int_Cafeteria", (*uv_to_xy(-63.5, -62.0), bc_z + 1.7), (*uv_to_xy(-36.0, -75.0), bc_z + 1.3), col_cam, lens=22)
    add_camera("Cam_Int_Library", (*uv_to_xy(-41.0, -58.5), lib_z + 1.7), (*uv_to_xy(-41.0, -72.0), lib_z + 1.2), col_cam, lens=22)

    int_blend = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_03_Exterior_Interior.blend")
    bpy.ops.wm.save_as_mainfile(filepath=int_blend)
    print("Saved Phase 4:", int_blend)

    int_dir = os.path.join(BASE_DIR, "renders", "interior")
    for cname, fname in [
        ("Cam_Int_Lobby", "int_blocka_lobby.png"),
        ("Cam_Int_Auditorium", "int_auditorium.png"),
        ("Cam_Int_Cafeteria", "int_cafeteria.png"),
        ("Cam_Int_Library", "int_hu_beg_library.png"),
    ]:
        scene.camera = bpy.data.objects[cname]
        scene.render.filepath = os.path.join(int_dir, fname)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    build_exterior_and_interiors()
