"""Phase 2 Exterior Geometry & Global Foundation Builder -> blend/FAST_Islamabad_Phase2_Geometry.blend.
Reads calibrated dimensions from measurements/campus_parameters.json and uses neutral
architectural clay materials (interiors disabled, no foliage clutter)."""
import os
import sys
import math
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
    uv_to_xy, xy_to_uv, terrain_z, feature_ground_z
)
from core.arch_materials import get_phase2_clay_materials
from build_blockout import build_terrain_mesh, build_polyline_ribbon, build_upright_wall, clip_pts_to_radius
from buildings.block_a_fsm import build_block_a
from buildings.block_b_fse import build_block_b
from buildings.block_c_d_computing import build_block_c, build_block_d_and_skybridges
from buildings.mosque_and_ancillary import (
    build_relocated_mosque, build_gates_carports_and_gazebos, build_sports_courts_and_fountain
)


def _setup_phase2_clay_lighting(scene, cam_col):
    """Set balanced neutral daylight studio lighting (avoids overexposing white clay)."""
    world = bpy.data.worlds.new("Phase2_Neutral_World")
    scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (0.36, 0.40, 0.46, 1.0)
        bg.inputs[1].default_value = 0.75

    sun_data = bpy.data.lights.new("Phase2_Key_Sun", type='SUN')
    sun_data.energy = 1.95
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("Phase2_Key_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(46.0), math.radians(18.0), math.radians(38.0))
    link_obj(sun_obj, cam_col)


def build_phase2_geometry():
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

    ep_pts = feats[1213959855]["local_pts"]
    ep_z = feature_ground_z(ep_pts, tp)
    ep_obj = create_extruded_polygon("East_Parking_Lot", ep_pts, ep_z - 0.5, 0.6, col_env, mats["asphalt"])
    set_confidence(ep_obj, "Verified", ["GIS-01", "VID-02"])

    # Graded East Plaza Terrace under Block C/D (z = 1.22m datum, smooth ramp East edge)
    plaza_z = params["site"]["east_plaza_graded_z_m"]
    plaza_pts = [uv_to_xy(-74.0, -86.0), uv_to_xy(66.0, -86.0), uv_to_xy(66.0, -45.0), uv_to_xy(-74.0, -45.0)]
    pl_obj = create_extruded_polygon("East_Campus_Graded_Plaza", plaza_pts, -2.5, plaza_z + 2.5, col_env, mats["paver_grey"])
    set_confidence(pl_obj, "Estimated_Calibrated", ["IMG-OFF-01", "VID-07 (f_004)"])

    # 2. Lawns & Sports Grounds
    cs_pts = [uv_to_xy(-78.0, -43.0), uv_to_xy(-8.8, -43.0), uv_to_xy(-8.8, 42.0), uv_to_xy(-78.0, 42.0)]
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

    # 3. Refined Parametric Exterior Architecture
    blds = params["buildings"]
    build_block_a(col_ext, mats, tp, blds["Block_A_FSM"])
    build_block_b(col_ext, mats, tp, blds["Block_B_FSE"])
    build_block_c(col_ext, mats, tp, blds["Block_C_Computing"])
    build_block_d_and_skybridges(col_ext, mats, tp, blds["Block_D_Computing"])
    build_relocated_mosque(col_ext, mats, tp, blds["FAST_Mosque_Relocated"])
    build_gates_carports_and_gazebos(col_site, mats, tp)
    build_sports_courts_and_fountain(col_land, mats, tp, feats)

    # 4. Neutral Lighting & Verification Cameras
    _setup_phase2_clay_lighting(scene, col_cam)
    add_camera("Cam_Ortho_Top", (0, 0, 320), (0, 0, 0), col_cam, ortho=True, ortho_scale=390.0)
    add_camera("Cam_Aerial_NW", (*uv_to_xy(-125, 148), 68), (*uv_to_xy(-30, -25), 8), col_cam, lens=28)
    add_camera("Cam_Aerial_NE", (*uv_to_xy(110, 110), 62), (*uv_to_xy(-25, -40), 10), col_cam, lens=28)
    add_camera("Cam_BlockA_Front", (*uv_to_xy(-84, 18.0), 4.0), (*uv_to_xy(-130, 18.0), 10.0), col_cam, lens=28)
    add_camera("Cam_BlockB_Courtyard", (*uv_to_xy(-92, -32.0), 4.5), (*uv_to_xy(-124, -65.0), 8.5), col_cam, lens=26)
    add_camera("Cam_BlockCD_Front", (*uv_to_xy(-10, 28.0), 18.0), (*uv_to_xy(-8, -68.0), 14.0), col_cam, lens=26)

    scene.camera = bpy.data.objects["Cam_Aerial_NW"]
    out_blend = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_Phase2_Geometry.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("Saved:", out_blend)


if __name__ == "__main__":
    build_phase2_geometry()
