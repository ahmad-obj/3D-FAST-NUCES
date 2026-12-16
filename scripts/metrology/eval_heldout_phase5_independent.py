"""Strictly Independent Held-Out Phase 5.1 Evaluation Suite.

Calibrates camera pose & focal length ONLY on 5 completely unused references
that have ZERO prior citations across Phase 2/3/4/5 scripts, parameters, or reports:
  1. ho_ind_wm8_001 : references/images/drone_wm8/frame_001.jpg (1280x720, Jul 2024 NW aerial)
  2. ho_ind_l93_014 : references/images/drone_l93/frame_014.jpg (1280x720, Jun 2024 Pre-Block-D SE aerial)
  3. ho_ind_3am_005 : references/images/promo_3am/f_005.jpg      (1280x720, Jul 2025 SE aerial; masks Block D)
  4. ho_ind_px1_002 : references/images/tour_px1/f_002.jpg       (1280x720, Mid-2024 N/NW axial; masks Blocks A/B)
  5. ho_ind_6p8_002 : references/images/walk_6p8/f_002.jpg       (854x480,  May 2025 SE aerial; masks Block D)

Outputs `measurements/heldout_cameras_phase5_independent.json`.
"""
import json
import os
import sys
import cv2
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts", "metrology"))
from core.gis_loader import uv_to_xy
from calibrate_phase5_cameras import project_pts, solve_single_camera

OUT_PATH = os.path.join(BASE_DIR, "measurements", "heldout_cameras_phase5_independent.json")
MESH_LM_PATH = os.path.join(BASE_DIR, "validation", "mesh_landmarks_phase5_1.json")


def main():
    with open(MESH_LM_PATH) as f:
        mesh_lms = json.load(f)["landmarks"]

    specs = {
        "ho_ind_wm8_001": {
            "image": "references/images/drone_wm8/frame_001.jpg",
            "f_init": 980.0,
            "min_z": 15.0,
            "max_z": 90.0,
            "allow_k1": True,
            "pos_hint": [*uv_to_xy(-135.0, 95.0), 42.0],
            "exclude_mask_objs": [],
            "fit": {
                "C_Penthouse_NE_Roof":  (192.0, 245.0),
                "C_NE_Tower_Outer_Top": (176.0, 250.0),
                "C_NW_Tower_Outer_Top": (400.0, 242.0),
                "C_Penthouse_NW_Roof":  (406.0, 238.0),
                "C_L4_Cornice_NE":      (182.0, 330.0),
                "C_L4_Cornice_NW":      (404.0, 326.0),
                "B_Dome_apex":          (568.0, 286.0),
                "A_Dome_apex":          (784.0, 286.0),
            },
            "eval": {
                "C_Fin_Bay6_Top":       (296.0, 252.0),
                "C_NW_col_top":         (402.0, 354.0),
                "C_L3_Canopy_NW_W":     (406.0, 338.0),
            },
        },
        "ho_ind_l93_014": {
            "image": "references/images/drone_l93/frame_014.jpg",
            "f_init": 1200.0,
            "min_z": 15.0,
            "max_z": 120.0,
            "allow_k1": True,
            "pos_hint": [*uv_to_xy(120.0, 120.0), 45.0],
            "exclude_mask_objs": [],
            "fit": {
                "C_Penthouse_NE_Canopy": (884.0, 65.0),
                "C_NE_Tower_Outer_Top":  (880.0, 74.0),
                "C_NW_Tower_Outer_Top":  (1046.0, 72.0),
                "C_Penthouse_NW_Canopy": (1048.0, 64.0),
                "C_L4_Cornice_NE":       (882.0, 134.0),
                "C_L4_Cornice_NW":       (1052.0, 128.0),
                "C_NE_col_top":          (882.0, 174.0),
                "C_NW_col_top":          (1038.0, 170.0),
            },
            "eval": {
                "C_Fin_Bay6_Top":        (956.0, 82.0),
                "C_L3_Canopy_NE_E":      (882.0, 152.0),
                "C_L3_Canopy_NW_W":      (1056.0, 148.0),
            },
        },
        "ho_ind_3am_005": {
            "image": "references/images/promo_3am/f_005.jpg",
            "f_init": 1000.0,
            "min_z": 25.0,
            "max_z": 140.0,
            "allow_k1": False,
            "pos_hint": [*uv_to_xy(135.0, 80.0), 58.0],
            "exclude_mask_objs": ["Block_D_Computing"],
            "fit": {
                "D_NE_roof":            (242.0, 344.0),
                "D_NW_roof":            (476.0, 262.0),
                "C_NW_Tower_Outer_Top": (536.0, 274.0),
                "C_L4_Cornice_NW":      (540.0, 324.0),
                "B_Dome_apex":          (566.0, 294.0),
                "A_Dome_apex":          (778.0, 286.0),
            },
            "eval": {
                "C_NE_Tower_Outer_Top": (492.0, 290.0),
                "C_L3_Canopy_NW_W":     (542.0, 336.0),
            },
        },
        "ho_ind_px1_002": {
            "image": "references/images/tour_px1/f_002.jpg",
            "f_init": 980.0,
            "min_z": 15.0,
            "max_z": 80.0,
            "allow_k1": True,
            "pos_hint": [*uv_to_xy(-65.0, 80.0), 28.0],
            "exclude_mask_objs": [
                "Block_A_FSM", "Block_A_Dome", "Block_A_East_Landing", "Block_A_Roof_Structures",
                "FSM_Courtyard", "FSM_Courtyard_Foliage",
                "Block_B_FSE", "Block_B_Dome", "Block_B_Stair_North", "Block_B_Stair_East",
                "Block_B_Roof_Structures", "Block_B_Courtyard", "Block_B_Courtyard_Foliage",
            ],
            "fit": {
                "C_NE_Tower_Outer_Top": (98.0, 92.0),
                "C_NW_Tower_Outer_Top": (416.0, 74.0),
                "C_L4_Cornice_NE":      (102.0, 176.0),
                "C_L4_Cornice_NW":      (434.0, 174.0),
                "C_NE_col_top":         (106.0, 240.0),
                "C_NW_col_top":         (406.0, 232.0),
                "C_Pergola_NW_top":     (404.0, 248.0),
            },
            "eval": {
                "C_Fin_Bay6_Top":       (258.0, 100.0),
                "C_L3_Canopy_NW_W":     (438.0, 206.0),
                "C_G1_Fascia_Mid":      (258.0, 240.0),
            },
        },
        "ho_ind_6p8_002": {
            "image": "references/images/walk_6p8/f_002.jpg",
            "f_init": 680.0,
            "min_z": 25.0,
            "max_z": 140.0,
            "allow_k1": True,
            "pos_hint": [*uv_to_xy(135.0, 75.0), 55.0],
            "exclude_mask_objs": ["Block_D_Computing"],
            "fit": {
                "D_NE_roof":            (246.0, 128.0),
                "D_NW_roof":            (400.0, 90.0),
                "C_NW_Tower_Outer_Top": (448.0, 92.0),
                "C_L4_Cornice_NW":      (452.0, 128.0),
                "B_Dome_apex":          (474.0, 110.0),
                "A_Dome_apex":          (650.0, 108.0),
            },
            "eval": {
                "C_L3_Canopy_NW_W":     (454.0, 138.0),
                "C_NW_col_top":         (450.0, 152.0),
            },
        },
    }

    cal = {}
    for cname, sp in specs.items():
        im = cv2.imread(os.path.join(BASE_DIR, sp["image"]))
        if im is None:
            raise FileNotFoundError(sp["image"])
        h, w = im.shape[:2]
        cx, cy = w * 0.5, h * 0.5
        fit_names = list(sp["fit"].keys())
        pts3d = np.array([mesh_lms[k]["world_xyz"] for k in fit_names], dtype=np.float64)
        pts2d = np.array([sp["fit"][k] for k in fit_names], dtype=np.float64)

        rv, tv, R, Cw, fl, k1_diag = solve_single_camera(
            pts3d, pts2d, w, h, sp["f_init"],
            min_z=sp.get("min_z", 1.5), max_z=sp.get("max_z", 160.0),
            allow_k1=sp.get("allow_k1", False), pos_hint=sp.get("pos_hint"),
        )
        pr_fit = project_pts(pts3d, rv, tv, fl, cx, cy, k1=0.0)
        fit_lms, fit_errs = {}, []
        for i, k in enumerate(fit_names):
            err = float(np.linalg.norm(pr_fit[i] - pts2d[i]))
            fit_errs.append(err)
            fit_lms[k] = {
                "obs_px": [float(pts2d[i, 0]), float(pts2d[i, 1])],
                "proj_px": [round(float(pr_fit[i, 0]), 2), round(float(pr_fit[i, 1]), 2)],
                "err_px": round(err, 2),
            }
        fit_rms = float(np.sqrt(np.mean(np.square(fit_errs))))

        eval_names = list(sp["eval"].keys())
        e_pts3d = np.array([mesh_lms[k]["world_xyz"] for k in eval_names], dtype=np.float64)
        e_pts2d = np.array([sp["eval"][k] for k in eval_names], dtype=np.float64)
        pr_eval = project_pts(e_pts3d, rv, tv, fl, cx, cy, k1=0.0)
        eval_lms, eval_errs = {}, []
        for i, k in enumerate(eval_names):
            err = float(np.linalg.norm(pr_eval[i] - e_pts2d[i]))
            eval_errs.append(err)
            eval_lms[k] = {
                "obs_px": [float(e_pts2d[i, 0]), float(e_pts2d[i, 1])],
                "proj_px": [round(float(pr_eval[i, 0]), 2), round(float(pr_eval[i, 1]), 2)],
                "err_px": round(err, 2),
            }
        eval_rms = float(np.sqrt(np.mean(np.square(eval_errs))))
        f35 = fl * 36.0 / float(w)
        print(
            f"[IndepHeldOut P5.1] {cname:16s}: f={f35:5.1f}mm C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.2f}) "
            f"FitRMS={fit_rms:5.2f}px ({100.0 * fit_rms / w:.2f}%W) | "
            f"UnseenRMS={eval_rms:5.2f}px ({100.0 * eval_rms / w:.2f}%W) k1={k1_diag}"
        )

        cal[cname] = {
            "image": sp["image"],
            "width": w,
            "height": h,
            "focal_px": round(float(fl), 2),
            "focal_35mm_equiv": round(float(f35), 2),
            "cx": cx,
            "cy": cy,
            "k1_radial_diag": k1_diag,
            "rvec": rv.tolist(),
            "tvec": tv.tolist(),
            "R_world_to_cam": R.tolist(),
            "cam_pos_world_xyz": Cw.tolist(),
            "exclude_mask_objs": sp.get("exclude_mask_objs", []),
            "reproj_rms_px": round(fit_rms, 2),
            "unseen_eval_rms_px": round(eval_rms, 2),
            "fit_landmarks": fit_lms,
            "eval_landmarks": eval_lms,
        }

    with open(OUT_PATH, "w") as f:
        json.dump(cal, f, indent=2)
    print(f"Saved {len(cal)} Independent Held-Out cameras -> {OUT_PATH}")


if __name__ == "__main__":
    main()
