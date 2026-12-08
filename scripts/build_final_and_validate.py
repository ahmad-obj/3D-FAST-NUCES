"""Phase 6 & 7: Build FAST_Islamabad_FINAL.blend, run validation, render final & comparison views, export GLB."""
import os
import sys
import shutil
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.gis_loader import BASE_DIR, uv_to_xy
from core.scene_utils import add_camera
from build_photorealistic import build_all_phases_to_photorealistic
from validate_scene import run_validation


def run_final_pipeline():
    # 1. Build clean corrected scene through Phase 5
    # Wait: run build_all_phases_to_photorealistic's geometry setup without redundant slow renders first,
    # or just run it & save FAST_Islamabad_FINAL.blend directly after!
    # Actually let's build cleanly in-memory by importing its steps or opening 04_Photorealistic after running it.
    # To avoid rendering 12 intermediate frames twice, let's check if we modify build_photorealistic to accept render=False!
    pass


if __name__ == "__main__":
    build_all_phases_to_photorealistic(render_previews=False)

    final_blend = os.path.join(BASE_DIR, "blend", "FAST_Islamabad_FINAL.blend")
    bpy.ops.wm.save_as_mainfile(filepath=final_blend)
    print("Saved Phase 7 FINAL:", final_blend)

    # Copy all 5 checkpoints to deliverables/
    deliv_dir = os.path.join(BASE_DIR, "deliverables")
    for bn in [
        "FAST_Islamabad_01_Blockout.blend",
        "FAST_Islamabad_02_Exterior.blend",
        "FAST_Islamabad_03_Exterior_Interior.blend",
        "FAST_Islamabad_04_Photorealistic.blend",
        "FAST_Islamabad_FINAL.blend",
    ]:
        src = os.path.join(BASE_DIR, "blend", bn)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(deliv_dir, bn))

    # Render additional Final Presentation & Reference-Matched Views
    scene = bpy.context.scene
    col_cam = bpy.data.collections["05_Cameras_And_Lights"]
    add_camera("Cam_Detail_Fountain", (*uv_to_xy(-92.0, 11.0), 3.0), (*uv_to_xy(-106.0, 17.5), 3.8), col_cam, lens=35)
    add_camera("Cam_Match_Campus1_NE", (*uv_to_xy(48.0, 22.0), 28.0), (*uv_to_xy(-8.0, -68.0), 14.0), col_cam, lens=28)

    bpy.ops.wm.save_as_mainfile(filepath=final_blend)
    shutil.copy2(final_blend, os.path.join(deliv_dir, "FAST_Islamabad_FINAL.blend"))

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.cycles.samples = 20

    final_dir = os.path.join(BASE_DIR, "renders", "final")
    final_map = [
        ("Cam_Ortho_Top", "01_ortho_campus_overview.png"),
        ("Cam_Aerial_NW", "02_aerial_nw_hero.png"),
        ("Cam_BlockA_Front", "04_block_a_fsm_front.png"),
        ("Cam_BlockB_Courtyard", "05_block_b_fse_courtyard.png"),
        ("Cam_BlockCD_Front", "06_block_cd_computing_front.png"),
        ("Cam_Mosque_Courts", "07_mosque_and_sports_courts.png"),
        ("Cam_Ground_Avenue", "08_ground_central_avenue.png"),
        ("Cam_Detail_Fountain", "09_detail_fountain_plaza.png"),
        ("Cam_Match_Campus1_NE", "10_match_block_cd_ne.png"),
    ]
    for cname, fname in final_map:
        scene.camera = bpy.data.objects[cname]
        scene.render.filepath = os.path.join(final_dir, fname)
        bpy.ops.render.render(write_still=True)

    # Golden hour final shot
    sun_day = bpy.data.objects["Sun_Key"]
    sun_gold = bpy.data.objects["Sun_GoldenHour"]
    sun_day.hide_render = True
    sun_gold.hide_render = False
    scene.camera = bpy.data.objects["Cam_Aerial_NE"]
    scene.render.filepath = os.path.join(final_dir, "03_aerial_ne_golden_hour.png")
    bpy.ops.render.render(write_still=True)
    sun_day.hide_render = False
    sun_gold.hide_render = True

    # Run validation audit on FINAL blend
    run_validation(final_blend)

    # Export lightweight GLB for interactive web/viewer exploration (hide distant 2km backdrop & lights)
    glb_path = os.path.join(deliv_dir, "FAST_Islamabad_Campus.glb")
    if "Context_Neighbor_And_Margalla_Hills" in bpy.data.objects:
        bpy.data.objects["Context_Neighbor_And_Margalla_Hills"].hide_viewport = True
        bpy.data.objects["Context_Neighbor_And_Margalla_Hills"].select_set(False)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_visible=True,
        export_apply=True,
    )
    print("Exported GLB:", glb_path)
