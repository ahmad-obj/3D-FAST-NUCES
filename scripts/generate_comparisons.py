#!/usr/bin/env python3
"""
Phase 2 Camera-Matched Reference Comparison Pipeline.

Usage:
  1) Inside Blender (renders calibrated cameras + overview cameras):
     blender -b blend/FAST_Islamabad_Phase2_Geometry.blend --python scripts/generate_comparisons.py -- --mode render --tag p2_anchor_a
     blender -b blend/FAST_Islamabad_02_Exterior_Baseline_main.blend --python scripts/generate_comparisons.py -- --mode render --tag baseline

  2) In .venv/bin/python (computes 50/50 overlays, Canny structural edge overlaps, reprojection plates, and Before-vs-After plates):
     .venv/bin/python scripts/generate_comparisons.py --mode compose --tag p2_anchor_a [--compare-baseline baseline]
"""
import argparse
import json
import math
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CAL_CAMS_PATH = os.path.join(BASE_DIR, "measurements", "calibrated_cameras.json")


def render_in_blender(tag: str, cams_filter=None, max_w: int = 1280, samples: int = 16, clay_override: bool = False, cameras_file: str = None, skip_overviews: bool = False):
    import bpy
    from mathutils import Matrix, Vector

    cam_path = cameras_file if cameras_file else CAL_CAMS_PATH
    with open(cam_path, "r") as f:
        cal_cams = json.load(f)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'

    # Ensure 06_Interiors is hidden during Phase 2 Exterior evaluation
    for col in bpy.data.collections:
        if "Interior" in col.name:
            col.hide_render = True
            col.hide_viewport = True

    if clay_override:
        sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
        from core.arch_materials import get_phase2_clay_materials
        clay_mats = get_phase2_clay_materials()
        # Map material slots by substring/suffix if original Mat_ name matches
        for obj in bpy.data.objects:
            if obj.type != 'MESH':
                continue
            for slot in obj.material_slots:
                if slot.material is None:
                    continue
                mname = slot.material.name
                # Match known keys
                matched = None
                for k, cm in clay_mats.items():
                    if k in mname.lower() or mname == cm.name:
                        matched = cm
                        break
                if matched is None:
                    if "Glass" in mname:
                        matched = clay_mats["glass_green"]
                    elif "Brick" in mname:
                        matched = clay_mats["peach_brick"]
                    elif "Turquoise" in mname:
                        matched = clay_mats["turquoise_tile"]
                    elif "Sandstone" in mname:
                        matched = clay_mats["sandstone"]
                    elif "Computing" in mname:
                        matched = clay_mats["comp_white"]
                    elif "Grass" in mname:
                        matched = clay_mats["grass"]
                    else:
                        matched = clay_mats["paver_grey"]
                slot.material = matched

    out_dir = os.path.join(BASE_DIR, "renders", "cam_match", tag)
    os.makedirs(out_dir, exist_ok=True)

    cam_col = bpy.data.collections.get("05_Cameras_And_Lights") or scene.collection

    # Ensure crisp neutral daylight so structural edges & overhangs are well-defined without muddy dark shadows
    if not any(o.type == 'LIGHT' and o.data.type == 'SUN' for o in bpy.data.objects):
        ld = bpy.data.lights.new("Cal_Sun", type='SUN')
        ld.energy = 3.2
        lo = bpy.data.objects.new("Cal_Sun", ld)
        lo.rotation_euler = (math.radians(48), math.radians(15), math.radians(32))
        cam_col.objects.link(lo)

    for cname, info in cal_cams.items():
        if cams_filter and cname not in cams_filter:
            continue
        w, h = int(info["width"]), int(info["height"])
        rw = min(w, max_w)
        rh = max(2, int(round(h * (rw / float(w)))))
        focal_px = float(info["focal_px"])

        # OpenCV -> Blender matrix_world transform:
        # R_cv maps world -> cv_cam (+X right, +Y down, +Z forward)
        # M_bl = R_cv^T @ diag(1, -1, -1)
        R_cv = Matrix(info["R_world_to_cam"])
        t_cv = Vector(info["tvec"])
        C_world = -(R_cv.transposed() @ t_cv)
        flip = Matrix(((1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0)))
        R_bl = R_cv.transposed() @ flip

        mat_w = Matrix.Translation(C_world) @ R_bl.to_4x4()

        cam_name = f"CalCam_{cname}"
        if cam_name in bpy.data.objects:
            cam_obj = bpy.data.objects[cam_name]
        else:
            cam_data = bpy.data.cameras.new(cam_name)
            cam_obj = bpy.data.objects.new(cam_name, cam_data)
            cam_col.objects.link(cam_obj)

        cam_obj.data.type = 'PERSP'
        cam_obj.data.sensor_fit = 'HORIZONTAL'
        cam_obj.data.sensor_width = 36.0
        cam_obj.data.lens = focal_px * 36.0 / float(w)
        cam_obj.data.clip_start = 0.5
        cam_obj.data.clip_end = 5000.0
        cam_obj.matrix_world = mat_w

        scene.camera = cam_obj
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        out_p = os.path.join(out_dir, f"{cname}.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[render:{tag}] {cname} -> {out_p} ({rw}x{rh}, lens={cam_obj.data.lens:.1f}mm)")

    # Also render global overview/section verification views if present
    for cam_name in ("Cam_Ortho_Top", "Cam_Aerial_NW", "Cam_Aerial_NE", "Cam_BlockA_Front", "Cam_BlockB_Courtyard", "Cam_BlockCD_Front"):
        if cams_filter is not None or skip_overviews:
            continue
        if cam_name in bpy.data.objects:
            scene.camera = bpy.data.objects[cam_name]
            scene.render.resolution_x = 1280
            scene.render.resolution_y = 720
            out_p = os.path.join(out_dir, f"{cam_name}.png")
            scene.render.filepath = out_p
            bpy.ops.render.render(write_still=True)
            print(f"[render:{tag}] {cam_name} -> {out_p}")


def compose_comparisons(tag: str, baseline_tag: str = None, cams_filter=None, cameras_file: str = None):
    import cv2
    import numpy as np

    cam_path = cameras_file if cameras_file else CAL_CAMS_PATH
    with open(cam_path, "r") as f:
        cal_cams = json.load(f)

    ren_dir = os.path.join(BASE_DIR, "renders", "cam_match", tag)
    base_dir = os.path.join(BASE_DIR, "renders", "cam_match", baseline_tag) if baseline_tag else None
    out_dir = os.path.join(BASE_DIR, "renders", "validation")
    os.makedirs(out_dir, exist_ok=True)

    metrics = {}
    for cname, info in cal_cams.items():
        if cams_filter and cname not in cams_filter:
            continue
        ren_p = os.path.join(ren_dir, f"{cname}.png")
        ref_p = os.path.join(BASE_DIR, info["image"])
        if not os.path.exists(ren_p) or not os.path.exists(ref_p):
            continue

        ren = cv2.imread(ren_p)
        ref = cv2.imread(ref_p)
        rh, rw = ren.shape[:2]
        if ref.shape[0] != rh or ref.shape[1] != rw:
            ref = cv2.resize(ref, (rw, rh), interpolation=cv2.INTER_AREA)

        # 1. Alpha 50/50 Overlay
        alpha_ov = cv2.addWeighted(ref, 0.50, ren, 0.50, 0.0)

        # 2. Structural Edge Alignment Map (Ref=Red, Model=Cyan, Overlap=White)
        g_ref = cv2.GaussianBlur(cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), (5, 5), 1.0)
        g_ren = cv2.GaussianBlur(cv2.cvtColor(ren, cv2.COLOR_BGR2GRAY), (3, 3), 0.8)
        e_ref = cv2.Canny(g_ref, 55, 140)
        e_ren = cv2.Canny(g_ren, 35, 100)

        # Compute edge-to-edge symmetric chamfer distance (upper-building region to avoid noisy foliage bottom if small ground cam)
        e_ref_d = cv2.dilate(e_ref, np.ones((3, 3), np.uint8))
        e_ren_d = cv2.dilate(e_ren, np.ones((3, 3), np.uint8))
        precision = float(np.sum((e_ren > 0) & (e_ref_d > 0)) / max(1, np.sum(e_ren > 0)))
        recall = float(np.sum((e_ref > 0) & (e_ren_d > 0)) / max(1, np.sum(e_ref > 0)))
        edge_f1 = 2 * precision * recall / max(1e-6, precision + recall)

        edge_vis = (ref * 0.30).astype(np.uint8)
        edge_vis[e_ref > 0] = (40, 40, 255)   # Red = Ref photo edges
        edge_vis[e_ren > 0] = (255, 230, 0)   # Cyan = Model edges
        edge_vis[(e_ref > 0) & (e_ren_d > 0)] = (255, 255, 255)  # White = Aligned match

        # Annotate projected landmarks on Reference panel
        ref_ann = ref.copy()
        sx = rw / float(info["width"])
        sy = rh / float(info["height"])
        for lname, lm in info.get("landmarks", {}).items():
            px, py = int(round(lm["obs_px"][0] * sx)), int(round(lm["obs_px"][1] * sy))
            cv2.drawMarker(ref_ann, (px, py), (0, 255, 0), cv2.MARKER_CROSS, 12, 1)

        def label_panel(img, txt):
            im = img.copy()
            cv2.rectangle(im, (0, 0), (rw, 30), (15, 15, 18), -1)
            cv2.putText(im, txt, (10, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (240, 240, 240), 1, cv2.LINE_AA)
            return im

        p1 = label_panel(ref_ann, f"REFERENCE: {os.path.basename(ref_p)} (PnP RMS={info['reproj_rms_px']}px)")
        p2 = label_panel(ren, f"MODEL ({tag}): Camera-Matched Clay ({info['focal_35mm_equiv']}mm eq)")
        p3 = label_panel(alpha_ov, "50/50 ALPHA OVERLAY (Geometry vs Photo)")
        p4 = label_panel(edge_vis, f"STRUCTURAL EDGES (Red=Ref, Cyan=Model, White=Match | EdgeF1={edge_f1:.2f})")

        plate = np.vstack([np.hstack([p1, p2]), np.hstack([p3, p4])])
        out_plate = os.path.join(out_dir, f"p2_{tag}_{cname}.png")
        cv2.imwrite(out_plate, plate)
        print(f"[compose:{tag}] {cname} -> {out_plate} (edge_f1={edge_f1:.3f})")
        metrics[cname] = {
            "pnp_rms_px": info["reproj_rms_px"],
            "edge_precision_3px": round(precision, 3),
            "edge_recall_3px": round(recall, 3),
            "edge_f1_3px": round(edge_f1, 3),
            "plate": out_plate,
        }

        # 3. Optional Before-vs-After Plate
        if base_dir and os.path.exists(os.path.join(base_dir, f"{cname}.png")):
            bas = cv2.imread(os.path.join(base_dir, f"{cname}.png"))
            if bas.shape[:2] != (rh, rw):
                bas = cv2.resize(bas, (rw, rh))
            b_ov = cv2.addWeighted(ref, 0.45, bas, 0.55, 0.0)
            a_ov = cv2.addWeighted(ref, 0.45, ren, 0.55, 0.0)
            ba_plate = np.vstack([
                np.hstack([label_panel(ref, f"REFERENCE ({os.path.basename(ref_p)})"),
                           label_panel(ren, f"AFTER ({tag})"),]),
                np.hstack([label_panel(b_ov, "BEFORE (Main Baseline) 55% Overlay"),
                           label_panel(a_ov, f"AFTER ({tag}) 55% Overlay")]),
            ])
            ba_out = os.path.join(out_dir, f"before_after_{tag}_{cname}.png")
            cv2.imwrite(ba_out, ba_plate)
            print(f"[before_after] {cname} -> {ba_out}")

    rep_path = os.path.join(out_dir, f"comparison_metrics_{tag}.json")
    with open(rep_path, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"Wrote {rep_path}")


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["render", "compose"], default="render")
    ap.add_argument("--tag", default="phase2")
    ap.add_argument("--baseline-tag", default=None)
    ap.add_argument("--cams", nargs="*", default=None)
    ap.add_argument("--max-w", type=int, default=1280)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--clay-override", action="store_true")
    ap.add_argument("--cameras-file", default=None)
    ap.add_argument("--skip-overviews", action="store_true")
    args = ap.parse_args(argv)

    cam_file = os.path.join(BASE_DIR, args.cameras_file) if (args.cameras_file and not os.path.isabs(args.cameras_file)) else args.cameras_file

    if args.mode == "render":
        render_in_blender(
            args.tag, cams_filter=args.cams, max_w=args.max_w, samples=args.samples,
            clay_override=args.clay_override, cameras_file=cam_file, skip_overviews=args.skip_overviews,
        )
    else:
        compose_comparisons(args.tag, baseline_tag=args.baseline_tag, cams_filter=args.cams, cameras_file=cam_file)


if __name__ == "__main__":
    main()
