"""Held-Out Phase 4 Block B Evaluation Suite (Strictly Frozen Geometry Pose + F1 Check).

Calibrates camera pose & focal length ONLY on 5 locked Block B / A-B / B-C held-out frames
never inspected during Pass 1 or Pass 2 geometry modeling, outputting
`measurements/heldout_cameras_phase4.json` with FitRMS and UnseenRMS.
"""
import json
import os
import sys
import cv2
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts", "metrology"))
from calibrate_phase3_cameras import _project
from calibrate_phase4_cameras import solve_camera_pnp_lsq

HO_CAMS_P4_PATH = os.path.join(BASE_DIR, "measurements", "heldout_cameras_phase4.json")
MESH_LM_P4_PATH = os.path.join(BASE_DIR, "validation", "mesh_landmarks_phase4.json")


def main():
    with open(MESH_LM_P4_PATH) as f:
        mesh_lms = json.load(f)["landmarks"]

    ho_specs = {
        "ho_b_wm8_004": {
            "image": "references/images/drone_wm8/frame_004.jpg",
            "f_init": 950.0,
            "min_cam_z": 6.0,
            "fit": {
                "B_Ch_Portal_N_cornice": (720.0, 224.0),
                "B_Ch_Portal_E_cornice": (485.0, 228.0),
                "B_Ch_Portal_base_N":    (715.0, 452.0),
                "B_Ch_Portal_base_E":    (488.0, 454.0),
                "B_EStair_W_cornice":    (195.0, 238.0),
                "B_EStair_W_base":       (202.0, 502.0),
                "B_NStair_S_cornice":    (905.0, 222.0),
                "B_NStair_N_cornice":    (1125.0, 200.0),
                "B_NStair_N_base":       (1122.0, 540.0),
            },
            "eval": {
                "B_Dome_apex":           (612.0, 102.0),
                "B_Fount_apex":          (502.0, 508.0),
                "B_E_Wing_mid_L1":       (322.0, 342.0),
                "B_N_Wing_mid_L1":       (812.0, 336.0),
            },
        },
        "ho_b_0w_b17": {
            "image": "references/images/p4_extract/0w_b_17_t071.0.jpg",
            "f_init": 580.0,
            "min_cam_z": 6.0,
            "fit": {
                "B_Ch_Portal_base_E":    (200.0, 152.0),
                "B_Ch_Portal_base_N":    (352.0, 146.0),
                "B_Ch_Door_bot_E":       (238.0, 142.0),
                "B_Ch_Door_bot_N":       (295.0, 138.0),
                "B_Ch_Portal_L1_E":      (200.0, 48.0),
                "B_Ch_Portal_L1_N":      (352.0, 42.0),
                "B_Fount_apex":          (360.0, 238.0),
                "B_Fount_Rim_SW":        (332.0, 232.0),
            },
            "eval": {
                "B_Fount_Rim_NE":        (388.0, 286.0),
                "B_N_Wing_mid_L1":       (442.0, 65.0),
                "B_E_Wing_mid_L1":       (102.0, 72.0),
            },
        },
        "ho_b_omh_b12": {
            "image": "references/images/p4_extract/omh_b_12_t198.0.jpg",
            "f_init": 440.0,
            "min_cam_z": 3.4,
            "fit": {
                "B_Ch_Portal_base_N":    (98.0, 290.0),
                "B_Ch_Portal_L1_N":      (98.0, 142.0),
                "B_NStair_S_cornice":    (340.0, 62.0),
                "B_NStair_N_cornice":    (452.0, 76.0),
                "B_NStair_S_L1":         (350.0, 152.0),
                "B_NStair_S_base":       (355.0, 250.0),
                "B_NStair_N_base":       (455.0, 235.0),
                "A_SE_corner_roof":      (602.0, 20.0),
                "A_SE_corner_base":      (602.0, 185.0),
            },
            "eval": {
                "B_N_Wing_mid_L1":       (220.0, 135.0),
                "A_SE_glass_wrap_bot":   (602.0, 108.0),
            },
        },
        "ho_b_l93_003": {
            "image": "references/images/drone_l93/frame_003.jpg",
            "f_init": 980.0,
            "min_cam_z": 3.4,
            "max_cam_z": 7.5,
            "fit": {
                "B_EStair_W_cornice":    (1015.0, 342.0),
                "B_EStair_E_cornice":    (832.0, 362.0),
                "B_EStair_W_base":       (1015.0, 540.0),
                "B_EStair_E_base":       (838.0, 535.0),
                "B_Corner_NE_East_roof": (748.0, 376.0),
                "B_Corner_NE_East_base": (750.0, 520.0),
                "B_BC_Bridge_roof_W":    (735.0, 392.0),
                "B_BC_Bridge_roof_E":    (672.0, 382.0),
                "C_NW_roof":             (395.0, 295.0),
            },
            "eval": {
                "B_E_Wing_mid_L1":       (1225.0, 435.0),
                "C_NW_col_top":          (402.0, 505.0),
            },
        },
        "ho_b_0w_b18": {
            "image": "references/images/p4_extract/0w_b_18_t074.0.jpg",
            "f_init": 540.0,
            "min_cam_z": 18.0,
            "fit": {
                "A_Dome_apex":           (338.0, 92.0),
                "A_SE_corner_roof":      (112.0, 135.0),
                "A_SE_corner_base":      (108.0, 224.0),
                "A_NE_corner_roof":      (576.0, 152.0),
                "A_NE_corner_base":      (562.0, 224.0),
                "A_Pav_S_eave":          (290.0, 114.0),
                "A_Pav_N_eave":          (406.0, 118.0),
                "B_Corner_NE_North_roof":(95.0, 152.0),
            },
            "eval": {
                "B_Domelet_North_apex":  (92.0, 142.0),
                "A_East_Landing_NE":     (362.0, 225.0),
                "A_East_Landing_SE":     (288.0, 225.0),
            },
        },
    }

    cal = {}
    for cname, sp in ho_specs.items():
        im = cv2.imread(os.path.join(BASE_DIR, sp["image"]))
        h, w = im.shape[:2]
        fit_names = list(sp["fit"].keys())
        pts3d = np.array([mesh_lms[k]["world_xyz"] for k in fit_names], dtype=np.float64)
        pts2d = np.array([sp["fit"][k] for k in fit_names], dtype=np.float64)

        rv, tv, R, Cw, fl = solve_camera_pnp_lsq(
            pts3d, pts2d, w, h, sp["f_init"], optimize_focal=True,
            min_cam_z=sp.get("min_cam_z", 1.1), max_cam_z=sp.get("max_cam_z", 220.0),
        )
        cx, cy = w * 0.5, h * 0.5
        pr_fit = _project(pts3d, rv, tv, fl, cx, cy)
        fit_lms, fit_errs = {}, []
        for i, k in enumerate(fit_names):
            err = float(np.linalg.norm(pr_fit[i] - pts2d[i]))
            fit_errs.append(err)
            fit_lms[k] = {
                "obs_px": [float(pts2d[i, 0]), float(pts2d[i, 1])],
                "proj_px": [round(float(pr_fit[i, 0]), 2), round(float(pr_fit[i, 1]), 2)],
                "err_px": round(err, 2),
            }

        eval_names = list(sp["eval"].keys())
        e_pts3d = np.array([mesh_lms[k]["world_xyz"] for k in eval_names], dtype=np.float64)
        e_pts2d = np.array([sp["eval"][k] for k in eval_names], dtype=np.float64)
        pr_eval = _project(e_pts3d, rv, tv, fl, cx, cy)
        eval_lms, eval_errs = {}, []
        for i, k in enumerate(eval_names):
            err = float(np.linalg.norm(pr_eval[i] - e_pts2d[i]))
            eval_errs.append(err)
            eval_lms[k] = {
                "obs_px": [float(e_pts2d[i, 0]), float(e_pts2d[i, 1])],
                "proj_px": [round(float(pr_eval[i, 0]), 2), round(float(pr_eval[i, 1]), 2)],
                "err_px": round(err, 2),
            }

        fit_rms = float(np.sqrt(np.mean(np.square(fit_errs))))
        eval_rms = float(np.sqrt(np.mean(np.square(eval_errs))))
        cal[cname] = {
            "image": sp["image"],
            "width": w,
            "height": h,
            "focal_px": round(fl, 2),
            "focal_35mm_equiv": round(fl * 36.0 / w, 2),
            "cx": cx,
            "cy": cy,
            "rvec": [float(v) for v in rv],
            "tvec": [float(v) for v in tv],
            "R_world_to_cam": [[float(x) for x in row] for row in R],
            "cam_pos_world_xyz": [round(float(x), 3) for x in Cw],
            "reproj_rms_px": round(fit_rms, 2),
            "reproj_max_px": round(max(fit_errs), 2),
            "unseen_eval_rms_px": round(eval_rms, 2),
            "unseen_eval_max_px": round(max(eval_errs), 2),
            "landmarks": fit_lms,
            "fit_landmarks": fit_lms,
            "eval_landmarks": eval_lms,
        }
        print(f"[HeldOut P4] {cname:16s}: f={fl*36/w:5.1f}mm C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.2f}) "
              f"FitRMS={fit_rms:5.2f}px ({100*fit_rms/w:4.2f}%W) | UnseenRMS={eval_rms:5.2f}px ({100*eval_rms/w:4.2f}%W)")

    with open(HO_CAMS_P4_PATH, "w") as f:
        json.dump(cal, f, indent=2)
    print(f"Saved {len(cal)} Phase 4 held-out cameras -> {HO_CAMS_P4_PATH}")


if __name__ == "__main__":
    main()
