"""Phase 5 Photorealistic Master Pipeline:
Rebuilds draped lawns, exterior, interiors, landscaping, iconic trees, street furniture,
Margalla horizon, and multiple lighting configs -> saves 02_Exterior, 03_Exterior_Interior, 04_Photorealistic.
"""
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.scene_utils import (
    reset_scene, get_or_create_collection, set_confidence,
    create_extruded_polygon, create_draped_polygon, create_box_uv,
    setup_neutral_lighting, add_camera, link_obj,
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
from environment.campus_landscaping import build_landscaping_and_details


def build_all_phases_to_photorealistic(render_previews=True):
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

    np_z = terrain_z(*uv_to_xy(-65.0, 56.0), tp)
    np_obj = create_box_uv("North_Parking_Lot", -65.0, 56.0, 110.0, 34.0, np_z - 0.8, 0.86, ROT_RAD, col_env, mats["asphalt"])
    set_confidence(np_obj, "Estimated", ["VID-01", "GIS-01"])

    ep_pts = feats[1213959855]["local_pts"]
    ep_obj = create_draped_polygon("East_Parking_Lot", ep_pts, 0.06, terrain_z, tp, col_env, mats["asphalt"])
    set_confidence(ep_obj, "Verified", ["GIS-01", "VID-02"])

    # 2. Draped Lawns & Sports Grounds (follows exact terrain slope!)
    cs_pts = [
        uv_to_xy(-78.0, -43.0),
        uv_to_xy(-8.8, -43.0),
        uv_to_xy(-8.8, 36.0),
        uv_to_xy(-78.0, 36.0),
    ]
    for fid, name, mat, h, override_pts in [
        (1213959862, "Lawn_CS", mats["grass"], 0.08, cs_pts),
        (1213959864, "Lawn_FSM", mats["grass"], 0.14, None),
        (1213959863, "Lawn_EE", mats["grass"], 0.14, None),
        (1213959858, "Pitch_Cricket_Ground", mats["grass"], 0.08, None),
        (1213959859, "Court_Volleyball", mats["paver_grey"], 0.09, None),
        (1213959861, "Court_Cricket_Nets", mats["turf_green"], 0.10, None),
    ]:
        pts = override_pts if override_pts is not None else feats[fid]["local_pts"]
        obj = create_draped_polygon(name, pts, h, terrain_z, tp, col_land, mat)
        set_confidence(obj, "Verified", ["GIS-01", "VID-01"])

    # 3. Detailed Exterior Architecture
    build_block_a(col_ext, mats, tp)
    build_block_b(col_ext, mats, tp)
    build_block_c(col_ext, mats, tp)
    build_block_d_and_skybridges(col_ext, mats, tp)
    build_relocated_mosque(col_ext, mats, tp)
    build_gates_carports_and_gazebos(col_site, mats, tp)
    build_sports_courts_and_fountain(col_land, mats, tp, feats)

    # 4. Lighting & Cameras
    sun_obj = setup_neutral_lighting(scene, col_cam)
    add_camera("Cam_Ortho_Top", (0, 0, 320), (0, 0, 0), col_cam, ortho=True, ortho_scale=390.0)
    add_camera("Cam_Aerial_NW", (*uv_to_xy(-125, 148), 68), (*uv_to_xy(-30, -25), 8), col_cam, lens=28)
    add_camera("Cam_Aerial_NE", (*uv_to_xy(110, 110), 62), (*uv_to_xy(-25, -40), 10), col_cam, lens=28)
    add_camera("Cam_BlockA_Front", (*uv_to_xy(-90.5, 17.5), 4.0), (*uv_to_xy(-132, 17.5), 10.0), col_cam, lens=26)
    add_camera("Cam_BlockB_Courtyard", (*uv_to_xy(-86, -32.0), 4.5), (*uv_to_xy(-115, -62.0), 9.0), col_cam, lens=28)
    add_camera("Cam_BlockCD_Front", (*uv_to_xy(-10, 28.0), 18.0), (*uv_to_xy(-8, -68.0), 14.0), col_cam, lens=26)
    add_camera("Cam_Ground_Avenue", (*uv_to_xy(-81.0, 82.0), 2.2), (*uv_to_xy(-81.0, -50.0), 7.5), col_cam, lens=28)
    add_camera("Cam_Mosque_Courts", (*uv_to_xy(-2.0, -8.0), 14.0), (*uv_to_xy(26.0, 54.0), 3.0), col_cam, lens=28)

    scene.camera = bpy.data.objects["Cam_Aerial_NW"]
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE_DIR, "blend", "FAST_Islamabad_02_Exterior.blend"))

    # 5. Toggleable Public Interiors (Phase 4)
    col_int = get_or_create_collection("06_Interiors")
    build_all_interiors(col_int, mats, tp)
    ba_z = terrain_z(*uv_to_xy(-136.45, 18.1), tp) + 0.35 + 0.95
    bc_z = terrain_z(*uv_to_xy(-40.8, -55.0), tp) + 0.25 - 3.55
    lib_z = terrain_z(*uv_to_xy(-40.8, -55.0), tp) + 0.25 + 11.45

    add_camera("Cam_Int_Lobby", (*uv_to_xy(-123.5, 18.0), ba_z + 1.65), (*uv_to_xy(-138.0, 18.0), ba_z + 1.55), col_cam, lens=24)
    add_camera("Cam_Int_Auditorium", (*uv_to_xy(-136.5, -13.5), ba_z + 3.2), (*uv_to_xy(-136.5, 1.5), ba_z + 1.2), col_cam, lens=22)
    add_camera("Cam_Int_Cafeteria", (*uv_to_xy(-63.5, -62.0), bc_z + 1.7), (*uv_to_xy(-36.0, -75.0), bc_z + 1.3), col_cam, lens=22)
    add_camera("Cam_Int_Library", (*uv_to_xy(-41.0, -58.5), lib_z + 1.7), (*uv_to_xy(-41.0, -72.0), lib_z + 1.2), col_cam, lens=22)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE_DIR, "blend", "FAST_Islamabad_03_Exterior_Interior.blend"))

    # 6. Phase 5: Landscaping, Iconic Trees, Street Furniture & Horizon Context
    col_veg = get_or_create_collection("07_Landscaping_And_Context")
    build_landscaping_and_details(col_veg, mats, tp, data["osm_features"])

    # Also add optional Golden Hour Sun object (disabled by default so Neutral Daylight is active)
    sun_gold_data = bpy.data.lights.new(name="Sun_GoldenHour", type='SUN')
    sun_gold_data.energy = 2.8
    sun_gold_data.color = (1.0, 0.72, 0.45)
    sun_gold_data.angle = 0.04
    sun_gold = bpy.data.objects.new("Sun_GoldenHour", sun_gold_data)
    sun_gold.rotation_euler = (1.28, 0.1, 2.05)
    link_obj(sun_gold, col_cam)
    sun_gold.hide_render = True
    sun_gold.hide_viewport = True

    ph_blend = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_04_Photorealistic.blend")
    bpy.ops.wm.save_as_mainfile(filepath=ph_blend)
    print("Saved Phase 5:", ph_blend)
    if not render_previews:
        return

    # Render key verification views across Phase 3/4 fixes + Phase 5 photorealistic daylight & golden hour
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 750
    scene.cycles.samples = 18

    # First render updated Block B & Block A & Interiors
    for cname, out_rel in [
        ("Cam_BlockA_Front", "renders/photoreal/block_a_front.png"),
        ("Cam_BlockB_Courtyard", "renders/photoreal/block_b_courtyard.png"),
        ("Cam_BlockCD_Front", "renders/photoreal/block_cd_front.png"),
        ("Cam_Aerial_NW", "renders/photoreal/aerial_nw_daylight.png"),
        ("Cam_Aerial_NE", "renders/photoreal/aerial_ne_daylight.png"),
        ("Cam_Ground_Avenue", "renders/photoreal/ground_avenue.png"),
        ("Cam_Mosque_Courts", "renders/photoreal/mosque_and_courts.png"),
        ("Cam_Int_Cafeteria", "renders/interior/int_cafeteria.png"),
        ("Cam_Int_Library", "renders/interior/int_hu_beg_library.png"),
        ("Cam_Int_Lobby", "renders/interior/int_blocka_lobby.png"),
        ("Cam_Int_Auditorium", "renders/interior/int_auditorium.png"),
    ]:
        scene.camera = bpy.data.objects[cname]
        scene.render.filepath = os.path.join(BASE_DIR, out_rel)
        bpy.ops.render.render(write_still=True)

    # Render one Golden Hour architectural hero shot
    sun_obj.hide_render = True
    sun_gold.hide_render = False
    scene.camera = bpy.data.objects["Cam_Aerial_NE"]
    scene.render.filepath = os.path.join(BASE_DIR, "renders/photoreal/aerial_ne_golden_hour.png")
    bpy.ops.render.render(write_still=True)
    sun_obj.hide_render = False
    sun_gold.hide_render = True


if __name__ == "__main__":
    build_all_phases_to_photorealistic()
