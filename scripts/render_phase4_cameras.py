"""Render verification camera views from a Phase 4 .blend into an output folder."""
import os
import sys
import bpy

def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = args[0] if args else "renders/phase4/p4_pass1_raw"
    cams = args[1:] if len(args) > 1 else [
        "Cam_BlockB_Courtyard",
        "Cam_BlockB_Front_Garden",
        "Cam_BlockB_Stair_North",
        "Cam_BlockB_Stair_East",
        "Cam_BlockB_Dome_Roof",
        "Cam_BlockB_West_South",
        "Cam_BlockB_BC_Bridge",
        "Cam_Ortho_Top",
    ]
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'

    for cname in cams:
        cam = bpy.data.objects.get(cname)
        if not cam:
            print(f"SKIP missing camera: {cname}")
            continue
        scene.camera = cam
        out_path = os.path.join(out_dir, f"{cname}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"Rendered: {out_path}")

if __name__ == "__main__":
    main()
