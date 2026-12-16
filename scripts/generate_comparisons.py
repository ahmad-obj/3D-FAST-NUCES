"""Camera-matched Blender Cycles clay render & reality-to-model visual comparison workstation.

Usage:
    # 1) Render camera-matched views + Workbench architectural masks inside Blender:
    blender -b blend/FAST_Islamabad_Phase3_Architectural_Fidelity.blend --python scripts/generate_comparisons.py -- --mode render --tag p3_blocka

    # 2) Compose 4-panel comparison plates, region zoom grids, before/after plates & masked metrics:
    .venv/bin/python scripts/generate_comparisons.py --mode compose --tag p3_blocka --baseline-tag p2_anchor_a
"""
import argparse
import json
import math
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CAL_PATH = os.path.join(BASE_DIR, "measurements", "calibrated_cameras.json")
MESH_LM_PATH = os.path.join(BASE_DIR, "validation", "mesh_landmarks_phase3.json")

_MASK_EXCLUDE_PREFIXES = (
    "Terrain_Master", "Ground_Master", "Lawn_", "Pitch_", "Court_",
    "Road_", "Service_", "Path_", "North_Parking", "East_Parking",
    "BlockA_North_Driveway", "Campus_Perimeter_Wall", "FSM_Courtyard_Foliage",
    "Block_B_Courtyard_Foliage", "CS_Lawn_Foliage", "Campus_Vegetation",
)


def _apply_blender_camera(cam_obj, info, w_orig, h_orig):
    """Apply OpenCV pinhole intrinsics (including principal-point shift) & extrinsics to a Blender camera."""
    from mathutils import Matrix

    R_cv = Matrix(info["R_world_to_cam"])
    C = info["cam_pos_world_xyz"]
    R_cam_to_world = R_cv.transposed() @ Matrix((
        (1.0, 0.0, 0.0),
        (0.0, -1.0, 0.0),
        (0.0, 0.0, -1.0),
    ))
    mat_w = Matrix.Translation(C) @ R_cam_to_world.to_4x4()

    focal_px = float(info["focal_px"])
    cx = float(info.get("cx", w_orig * 0.5))
    cy = float(info.get("cy", h_orig * 0.5))

    cam_obj.data.type = 'PERSP'
    cam_obj.data.sensor_fit = 'HORIZONTAL'
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.lens = focal_px * 36.0 / float(w_orig)
    cam_obj.data.shift_x = (0.5 * w_orig - cx) / float(w_orig)
    cam_obj.data.shift_y = (cy - 0.5 * h_orig) / float(w_orig)
    cam_obj.data.clip_start = 0.2
    cam_obj.data.clip_end = 1500.0
    cam_obj.matrix_world = mat_w


def _render_arch_masks(scene, cam_map, out_dir, rw_rh_map, cal_data=None, hide_foliage=False):
    """Render fast flat white-on-black architectural masks using Workbench."""
    mask_dir = os.path.join(out_dir, "masks")
    os.makedirs(mask_dir, exist_ok=True)
    prev_engine = scene.render.engine
    prev_film = scene.render.film_transparent
    prev_view_trans = scene.view_settings.view_transform

    hidden_state = {}
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        hidden_state[obj.name] = (obj.hide_render, obj.color[:])
        if obj.name.startswith(_MASK_EXCLUDE_PREFIXES) or (obj.users_collection and obj.users_collection[0].name == "03_Lawns_And_Sports"):
            obj.hide_render = True
        else:
            obj.hide_render = False
            obj.color = (1.0, 1.0, 1.0, 1.0)

    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'FLAT'
    scene.display.shading.color_type = 'OBJECT'
    scene.display.shading.background_type = 'WORLD'
    if scene.world:
        scene.world.color = (0.0, 0.0, 0.0)
        scene.world.use_nodes = False
    scene.view_settings.view_transform = 'Standard'

    for cname, cam_obj in cam_map.items():
        rw, rh = rw_rh_map[cname]
        ex_objs = []
        if cal_data and cname in cal_data:
            for oname in cal_data[cname].get("exclude_mask_objs", []):
                o = bpy.data.objects.get(oname)
                if o and not o.hide_render:
                    o.hide_render = True
                    ex_objs.append(o)
        scene.camera = cam_obj
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        scene.render.resolution_percentage = 100
        scene.render.filepath = os.path.join(mask_dir, f"{cname}.png")
        bpy.ops.render.render(write_still=True)
        for o in ex_objs:
            o.hide_render = False

    # Restore exact scene state cleanly without saving
    for name, (hr, col) in hidden_state.items():
        o = bpy.data.objects.get(name)
        if o:
            o.hide_render = hr
            o.color = col
    if scene.world:
        scene.world.use_nodes = True
    scene.view_settings.view_transform = prev_view_trans
    scene.render.film_transparent = prev_film
    scene.render.engine = prev_engine


def render_in_blender(tag: str, cams_filter=None, max_w: int = 1280, samples: int = 16,
                      clay_override: bool = False, cameras_file: str = None,
                      skip_overviews: bool = False, render_masks: bool = True,
                      hide_foliage: bool = False):
    global bpy
    import bpy

    cal_path = os.path.abspath(cameras_file) if cameras_file else CAL_PATH
    with open(cal_path) as f:
        cal = json.load(f)

    out_dir = os.path.join(BASE_DIR, "renders", "cam_match", tag)
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True

    if clay_override:
        clay = bpy.data.materials.new(name="Unified_Neutral_Clay")
        clay.use_nodes = True
        bsdf = next((n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            bsdf.inputs['Base Color'].default_value = (0.72, 0.70, 0.66, 1.0)
            bsdf.inputs['Roughness'].default_value = 0.75
        for obj in bpy.data.objects:
            if obj.type == 'MESH' and obj.data.materials:
                if obj.name.startswith(("Block_", "FAST_", "Site_")):
                    obj.data.materials[0] = clay

    foliage_hidden = []
    if hide_foliage:
        for obj in bpy.data.objects:
            if obj.type == 'MESH' and (obj.name.endswith("_Foliage") or obj.name.startswith("Campus_Vegetation")):
                foliage_hidden.append((obj, obj.hide_render))
                obj.hide_render = True

    cam_col = bpy.data.collections.get("05_Cameras_And_Lights") or scene.collection
    rendered_cams = {}
    rw_rh_map = {}

    for cname, info in cal.items():
        if cams_filter and cname not in cams_filter:
            continue
        w_orig, h_orig = int(info["width"]), int(info["height"])
        scale = min(1.0, float(max_w) / float(w_orig))
        rw = max(16, int(round(w_orig * scale / 2.0) * 2))
        rh = max(16, int(round(h_orig * scale / 2.0) * 2))

        cam_name = f"CalCam_{cname}"
        cam_obj = bpy.data.objects.get(cam_name)
        if cam_obj is None:
            cam_data = bpy.data.cameras.new(cam_name)
            cam_obj = bpy.data.objects.new(cam_name, cam_data)
            cam_col.objects.link(cam_obj)

        _apply_blender_camera(cam_obj, info, w_orig, h_orig)
        scene.camera = cam_obj
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        scene.render.resolution_percentage = 100
        out_p = os.path.join(out_dir, f"{cname}.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[render:{tag}] {cname} -> {out_p} ({rw}x{rh}, lens={cam_obj.data.lens:.1f}mm)")
        rendered_cams[cname] = cam_obj
        rw_rh_map[cname] = (rw, rh)

    if render_masks and rendered_cams:
        _render_arch_masks(scene, rendered_cams, out_dir, rw_rh_map, cal_data=cal, hide_foliage=hide_foliage)

    for obj, prev_hr in foliage_hidden:
        obj.hide_render = prev_hr

    if not skip_overviews and not cams_filter:
        ov_dir = os.path.join(out_dir, "overview")
        os.makedirs(ov_dir, exist_ok=True)
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        for cam_name in ("Cam_Ortho_Top", "Cam_Aerial_NW", "Cam_Aerial_NE", "Cam_BlockA_Front",
                         "Cam_BlockA_Oblique_NE", "Cam_BlockA_North", "Cam_BlockB_Courtyard", "Cam_BlockCD_Front"):
            cam = bpy.data.objects.get(cam_name)
            if cam is None:
                continue
            scene.camera = cam
            scene.render.filepath = os.path.join(ov_dir, f"{cam_name}.png")
            bpy.ops.render.render(write_still=True)


def _compute_edge_metrics(ref_bgr, mod_bgr, mask_gray=None, dilate_px=3):
    import cv2
    import numpy as np

    h, w = ref_bgr.shape[:2]
    g_ref = cv2.GaussianBlur(cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    g_mod = cv2.GaussianBlur(cv2.cvtColor(mod_bgr, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    e_ref = cv2.Canny(g_ref, 45, 130)
    e_mod = cv2.Canny(g_mod, 35, 110)

    if mask_gray is not None:
        m = (mask_gray > 127).astype(np.uint8) * 255
        # Dilate architecture mask slightly (~2% of width) so near-boundary silhouette edges are included
        rad = max(8, int(round(0.018 * w)))
        m_dil = cv2.dilate(m, np.ones((rad * 2 + 1, rad * 2 + 1), np.uint8)) > 0
        # Also suppress watermark top strips in official promo videos (top 8% corners)
        m_eval = m_dil.copy()
        m_eval[:int(0.08 * h), :int(0.14 * w)] = False
        m_eval[:int(0.08 * h), int(0.84 * w):] = False
    else:
        m_eval = np.ones((h, w), dtype=bool)

    er = (e_ref > 0) & m_eval
    em = (e_mod > 0) & m_eval

    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dilate_px * 2 + 1, dilate_px * 2 + 1))
    d_ref = cv2.dilate(er.astype(np.uint8) * 255, k) > 0
    d_mod = cv2.dilate(em.astype(np.uint8) * 255, k) > 0

    mod_matched = int(np.sum(em & d_ref))
    ref_matched = int(np.sum(er & d_mod))
    prec = mod_matched / max(1, int(np.sum(em)))
    rec = ref_matched / max(1, int(np.sum(er)))
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

    # Render visualization: dark background outside mask, red=ref only, cyan=model only, white=match
    edge_vis = np.zeros_like(ref_bgr)
    edge_vis[m_eval] = (20, 20, 20)
    edge_vis[~m_eval] = (8, 8, 8)
    edge_vis[er] = (0, 0, 235)
    edge_vis[em] = (235, 225, 0)
    edge_vis[(er & d_mod) | (em & d_ref)] = (255, 255, 255)
    return {
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "masked": mask_gray is not None,
    }, edge_vis


def _project_landmarks_cv(info, mesh_lms):
    """Project both fit_landmarks and unseen eval_landmarks using solved OpenCV pose & mesh 3D coords."""
    import cv2
    import numpy as np

    w, h = float(info["width"]), float(info["height"])
    f = float(info["focal_px"])
    cx = float(info.get("cx", w * 0.5))
    cy = float(info.get("cy", h * 0.5))
    K = np.array([[f, 0.0, cx], [0.0, f, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    R = np.array(info["R_world_to_cam"], dtype=np.float64)
    C = np.array(info["cam_pos_world_xyz"], dtype=np.float64)
    rvec, _ = cv2.Rodrigues(R)
    tvec = (-R @ C).reshape(3, 1)

    res = {"fit": [], "eval": []}
    for group_key, obs_dict in (("fit", info.get("fit_landmarks") or info.get("landmarks", {})),
                                ("eval", info.get("eval_landmarks", {}))):
        for lm_name, lm_entry in obs_dict.items():
            obs = lm_entry["obs_px"] if isinstance(lm_entry, dict) else lm_entry
            if lm_name in mesh_lms:
                X = np.array(mesh_lms[lm_name]["world_xyz"], dtype=np.float64).reshape(1, 1, 3)
                pr, _ = cv2.projectPoints(X, rvec, tvec, K, None)
                px, py = float(pr[0, 0, 0]), float(pr[0, 0, 1])
            elif isinstance(lm_entry, dict) and "proj_px" in lm_entry:
                px, py = float(lm_entry["proj_px"][0]), float(lm_entry["proj_px"][1])
            else:
                continue
            err = float(math.hypot(px - obs[0], py - obs[1]))
            res[group_key].append({
                "name": lm_name,
                "obs": [float(obs[0]), float(obs[1])],
                "proj": [round(px, 2), round(py, 2)],
                "err_px": round(err, 2),
                "err_pct_w": round(100.0 * err / w, 3),
            })
    return res


def _compose_region_sheet(cname, ref_bgr, mod_bgr, out_path):
    """Create 2x2 region zoom comparison sheet (Roof/Dome, Center Pav, Upper/Corners, Courtyard/Ground)."""
    import cv2
    import numpy as np

    h, w = ref_bgr.shape[:2]
    # Pick informative relative crop windows [x0, y0, x1, y1] tailored to architectural zones
    if "campus100" in cname or "ab_dev" in cname or "f013" in cname:
        crops = [
            ("1. Dome & Roof Cornice", (0.20, 0.12, 0.72, 0.56)),
            ("2. Center Pavilion / Portal", (0.45, 0.30, 0.85, 0.85)),
            ("3. SE Corner Wrap (L2+L3)", (0.18, 0.25, 0.55, 0.85)),
            ("4. Courtyard & Foreground", (0.05, 0.58, 0.95, 0.98)),
        ]
    elif "cam_b_" in cname or "ho_b_" in cname:
        crops = [
            ("1. Dome, Crown & Roof Canopy", (0.20, 0.04, 0.80, 0.45)),
            ("2. Chamfer Portal & Veranda", (0.18, 0.25, 0.82, 0.78)),
            ("3. Helical Stair & Wing Bays", (0.04, 0.22, 0.46, 0.82)),
            ("4. Front Garden, Fountain & Paths", (0.12, 0.55, 0.90, 0.98)),
        ]
    elif "cam_c_" in cname or "ho_c_" in cname:
        crops = [
            ("1. Upper L5-L7 Grid & Penthouses", (0.14, 0.08, 0.86, 0.45)),
            ("2. Mid L2-L4 Canopies & Corner Towers", (0.12, 0.25, 0.88, 0.65)),
            ("3. Lower G+L1 Slits & Diagonal Trusses", (0.12, 0.45, 0.88, 0.85)),
            ("4. North Plaza Pergola / CS Lawn / Bridge", (0.05, 0.50, 0.95, 0.96)),
        ]
    elif "0w" in cname or "courtyard_f022" in cname:
        crops = [
            ("1. East Landing & Rosebeds", (0.20, 0.00, 0.80, 0.35)),
            ("2. Stepped Notched Fountain", (0.35, 0.35, 0.68, 0.72)),
            ("3. NE Circular Planter", (0.65, 0.35, 0.98, 0.80)),
            ("4. Central Ave 2-Step Stair", (0.25, 0.70, 0.75, 1.00)),
        ]
    else:
        crops = [
            ("1. Roofline & Turquoise Dome", (0.25, 0.05, 0.75, 0.45)),
            ("2. Center Pavilion & Portal", (0.30, 0.25, 0.70, 0.88)),
            ("3. Wings, Oriels & L3 Cornice", (0.05, 0.25, 0.45, 0.82)),
            ("4. Corner Wrap & Courtyard", (0.55, 0.28, 0.96, 0.94)),
        ]

    tiles = []
    cell_w, cell_h = 460, 290
    for title, (fx0, fy0, fx1, fy1) in crops:
        x0, y0 = max(0, int(fx0 * w)), max(0, int(fy0 * h))
        x1, y1 = min(w, int(fx1 * w)), min(h, int(fy1 * h))
        if x1 - x0 < 32 or y1 - y0 < 32:
            continue
        cr_r = cv2.resize(ref_bgr[y0:y1, x0:x1], (cell_w, cell_h))
        cr_m = cv2.resize(mod_bgr[y0:y1, x0:x1], (cell_w, cell_h))
        cr_o = cv2.addWeighted(cr_r, 0.50, cr_m, 0.50, 0.0)
        strip = np.hstack([cr_r, cr_m, cr_o])
        bar = np.zeros((28, strip.shape[1], 3), dtype=np.uint8) + 22
        cv2.putText(bar, f"{title}   |   LEFT: Photo   CENTER: Model   RIGHT: 50/50 Overlay",
                    (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (235, 235, 235), 1, cv2.LINE_AA)
        tiles.append(np.vstack([bar, strip]))
    if tiles:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        cv2.imwrite(out_path, np.vstack(tiles))


def compose_comparisons(tag: str, baseline_tag: str = None, cams_filter=None,
                        cameras_file: str = None, landmarks_file: str = None,
                        shared_mask: bool = False, metrics_out: str = None):
    import cv2
    import numpy as np

    cal_path = os.path.abspath(cameras_file) if cameras_file else CAL_PATH
    with open(cal_path) as f:
        cal = json.load(f)

    lm_path = os.path.abspath(landmarks_file) if landmarks_file else MESH_LM_PATH
    mesh_lms = {}
    if os.path.exists(lm_path):
        with open(lm_path) as f:
            mesh_lms = json.load(f).get("landmarks", {})

    render_dir = os.path.join(BASE_DIR, "renders", "cam_match", tag)
    val_dir = os.path.join(BASE_DIR, "renders", "validation")
    reg_dir = os.path.join(val_dir, "regions")
    ba_dir = os.path.join(val_dir, "before_after")
    os.makedirs(val_dir, exist_ok=True)

    metrics = {}
    for cname, info in cal.items():
        if cams_filter and cname not in cams_filter:
            continue
        ref_path = os.path.join(BASE_DIR, info["image"])
        mod_path = os.path.join(render_dir, f"{cname}.png")
        mask_path = os.path.join(render_dir, "masks", f"{cname}.png")
        if not (os.path.exists(ref_path) and os.path.exists(mod_path)):
            continue

        ref = cv2.imread(ref_path)
        mod = cv2.imread(mod_path)
        rh, rw = mod.shape[:2]
        ref_r = cv2.resize(ref, (rw, rh), interpolation=cv2.INTER_AREA)
        mask_g = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE) if os.path.exists(mask_path) else None
        if mask_g is not None and mask_g.shape[:2] != (rh, rw):
            mask_g = cv2.resize(mask_g, (rw, rh), interpolation=cv2.INTER_NEAREST)
        if shared_mask and baseline_tag:
            b_mask_p = os.path.join(BASE_DIR, "renders", "cam_match", baseline_tag, "masks", f"{cname}.png")
            if os.path.exists(b_mask_p):
                b_mask = cv2.resize(cv2.imread(b_mask_p, cv2.IMREAD_GRAYSCALE), (rw, rh), interpolation=cv2.INTER_NEAREST)
                mask_g = cv2.bitwise_or(mask_g, b_mask) if mask_g is not None else b_mask

        # Compute landmark projections from mesh vertices when available
        lm_eval = _project_landmarks_cv(info, mesh_lms)
        fit_errs = [e["err_px"] for e in lm_eval["fit"]]
        eval_errs = [e["err_px"] for e in lm_eval["eval"]]

        unmasked_m, _ = _compute_edge_metrics(ref_r, mod, mask_gray=None)
        arch_m, edge_vis = _compute_edge_metrics(ref_r, mod, mask_gray=mask_g)

        # Annotated Reference Panel: green = fit, yellow = unseen eval
        ref_ann = ref_r.copy()
        sx = rw / float(info["width"])
        sy = rh / float(info["height"])
        for pt in lm_eval["fit"]:
            ox, oy = int(round(pt["obs"][0] * sx)), int(round(pt["obs"][1] * sy))
            px, py = int(round(pt["proj"][0] * sx)), int(round(pt["proj"][1] * sy))
            cv2.drawMarker(ref_ann, (ox, oy), (0, 255, 0), cv2.MARKER_CROSS, 12, 2)
            cv2.line(ref_ann, (ox, oy), (px, py), (0, 210, 0), 1)
        for pt in lm_eval["eval"]:
            ox, oy = int(round(pt["obs"][0] * sx)), int(round(pt["obs"][1] * sy))
            px, py = int(round(pt["proj"][0] * sx)), int(round(pt["proj"][1] * sy))
            cv2.drawMarker(ref_ann, (ox, oy), (0, 230, 255), cv2.MARKER_TILTED_CROSS, 12, 2)
            cv2.line(ref_ann, (ox, oy), (px, py), (0, 200, 255), 1)

        overlay = cv2.addWeighted(ref_r, 0.50, mod, 0.50, 0.0)

        def label_panel(img, txt):
            out = img.copy()
            cv2.rectangle(out, (0, 0), (rw, 26), (16, 16, 16), -1)
            cv2.putText(out, txt, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (240, 240, 240), 1, cv2.LINE_AA)
            return out

        fit_rms = math.sqrt(sum(e * e for e in fit_errs) / len(fit_errs)) if fit_errs else info.get("reproj_rms_px", 0.0)
        eval_rms = math.sqrt(sum(e * e for e in eval_errs) / len(eval_errs)) if eval_errs else None
        eval_str = f" | UnseenRMS={eval_rms:.1f}px" if eval_rms is not None else ""
        p1 = label_panel(ref_ann, f"REF: {os.path.basename(info['image'])} (FitRMS={fit_rms:.1f}px{eval_str})")
        p2 = label_panel(mod, f"MODEL ({tag}): Clay Render ({info.get('focal_35mm_equiv', 0):.1f}mm eq)")
        p3 = label_panel(overlay, "50/50 ALPHA OVERLAY (Geometry vs Photo)")
        p4 = label_panel(edge_vis, f"MASKED ARCH EDGES (Red=Ref, Cyan=Mod, White=Match | ArchF1={arch_m['f1']:.3f})")

        grid = np.vstack([np.hstack([p1, p2]), np.hstack([p3, p4])])
        max_out_w = 1920
        if grid.shape[1] > max_out_w:
            sc_out = max_out_w / float(grid.shape[1])
            grid = cv2.resize(grid, (max_out_w, int(round(grid.shape[0] * sc_out))), interpolation=cv2.INTER_AREA)
        out_plate = os.path.join(val_dir, f"{tag}_{cname}.png")
        cv2.imwrite(out_plate, grid)

        # Region-by-region zoom sheet
        _compose_region_sheet(cname, ref_r, mod, os.path.join(reg_dir, f"{tag}_{cname}_regions.png"))

        ba_info = {}
        if baseline_tag:
            b_mod_p = os.path.join(BASE_DIR, "renders", "cam_match", baseline_tag, f"{cname}.png")
            if os.path.exists(b_mod_p):
                b_mod = cv2.resize(cv2.imread(b_mod_p), (rw, rh), interpolation=cv2.INTER_AREA)
                bm_m, _ = _compute_edge_metrics(ref_r, b_mod, mask_gray=mask_g)
                ba_info = {"baseline_arch_f1": bm_m["f1"], "delta_arch_f1": round(arch_m["f1"] - bm_m["f1"], 4)}
                os.makedirs(ba_dir, exist_ok=True)
                bp1 = label_panel(ref_r, f"REF: {os.path.basename(info['image'])}")
                bp2 = label_panel(b_mod, f"BEFORE ({baseline_tag}) ArchF1={bm_m['f1']:.3f}")
                bp3 = label_panel(mod, f"AFTER ({tag}) ArchF1={arch_m['f1']:.3f}")
                bp4 = label_panel(edge_vis, f"MASKED ARCH DIFF (dF1={ba_info['delta_arch_f1']:+.3f})")
                ba_grid = np.vstack([np.hstack([bp1, bp2]), np.hstack([bp3, bp4])])
                if ba_grid.shape[1] > max_out_w:
                    sc_out = max_out_w / float(ba_grid.shape[1])
                    ba_grid = cv2.resize(ba_grid, (max_out_w, int(round(ba_grid.shape[0] * sc_out))))
                cv2.imwrite(os.path.join(ba_dir, f"ba_{tag}_{cname}.png"), ba_grid)

        metrics[cname] = {
            "fit_rms_px": round(fit_rms, 2),
            "fit_rms_pct_w": round(100.0 * fit_rms / float(info["width"]), 3),
            "eval_rms_px": round(eval_rms, 2) if eval_rms is not None else None,
            "eval_rms_pct_w": round(100.0 * eval_rms / float(info["width"]), 3) if eval_rms is not None else None,
            "arch_masked_edges": arch_m,
            "unmasked_edges": unmasked_m,
            "mask_mode": "shared_union" if (shared_mask and baseline_tag) else "model_mask",
            "eval_details": lm_eval["eval"],
            **ba_info,
        }
        print(f"[compose:{tag}] {cname} -> ArchF1={arch_m['f1']:.3f} (Unmasked={unmasked_m['f1']:.3f}) FitRMS={fit_rms:.1f}px{eval_str}")

    met_p = os.path.abspath(metrics_out) if metrics_out else os.path.join(val_dir, f"comparison_metrics_{tag}.json")
    os.makedirs(os.path.dirname(met_p), exist_ok=True)
    with open(met_p, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"Wrote {met_p}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["render", "compose"], required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--baseline-tag", default=None)
    ap.add_argument("--cams", nargs="*", default=None)
    ap.add_argument("--max-w", type=int, default=1280)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--clay-override", action="store_true")
    ap.add_argument("--cameras-file", default=None)
    ap.add_argument("--landmarks-file", default=None)
    ap.add_argument("--skip-overviews", action="store_true")
    ap.add_argument("--no-masks", action="store_true")
    ap.add_argument("--hide-foliage", action="store_true", help="Hide *_Foliage & Campus_Vegetation during render + mask for isolated arch comparisons.")
    ap.add_argument("--shared-mask", action="store_true", help="Combine tag & baseline_tag masks (union) for strictly shared visibility evaluation.")
    ap.add_argument("--metrics-out", default=None, help="Explicit output JSON path for compose metrics.")
    args = ap.parse_args(argv)

    if args.mode == "render":
        render_in_blender(
            args.tag, cams_filter=args.cams, max_w=args.max_w, samples=args.samples,
            clay_override=args.clay_override, cameras_file=args.cameras_file,
            skip_overviews=args.skip_overviews, render_masks=not args.no_masks,
            hide_foliage=args.hide_foliage,
        )
    else:
        compose_comparisons(
            args.tag, baseline_tag=args.baseline_tag, cams_filter=args.cams,
            cameras_file=args.cameras_file, landmarks_file=args.landmarks_file,
            shared_mask=args.shared_mask, metrics_out=args.metrics_out,
        )


if __name__ == "__main__":
    main()
