"""Calibrate Development Comparison Cameras strictly from actual Blender mesh landmarks.

Solves pinhole pose & focal length (`fit_landmarks`) against 3D world vertices
queried by `extract_mesh_landmarks.py` (`validation/mesh_landmarks_phase3.json`),
then measures out-of-sample projection residuals on separate `eval_landmarks`.

Never touches the 5 Held-Out Evaluation references (`campus-5.webp`, `drone_l93/frame_019.jpg`,
`walk_omh/f_008.jpg`, `tour_wk/f_023.jpg`, `drone_wm8/frame_002.jpg`).
"""
import json
import math
import os
import sys
import cv2
import numpy as np
from scipy.optimize import least_squares

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CAL_PATH = os.path.join(BASE_DIR, "measurements", "calibrated_cameras.json")
MESH_LM_PATH = os.path.join(BASE_DIR, "validation", "mesh_landmarks_phase3.json")


def _project(pts3d, rvec, tvec, f, cx, cy):
    K = np.array([[f, 0.0, cx], [0.0, f, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    pr, _ = cv2.projectPoints(pts3d.reshape(-1, 1, 3), rvec, tvec, K, None)
    return pr.reshape(-1, 2)


def solve_camera_pnp_lsq(pts3d, pts2d, w, h, f_init, optimize_focal=True):
    cx, cy = w * 0.5, h * 0.5
    best = None
    for fl in (f_init * 0.65, f_init, f_init * 1.40):
        K = np.array([[fl, 0.0, cx], [0.0, fl, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        for flag in (cv2.SOLVEPNP_EPNP, cv2.SOLVEPNP_SQPNP, cv2.SOLVEPNP_ITERATIVE):
            try:
                ok, rv, tv = cv2.solvePnP(pts3d, pts2d, K, None, flags=flag)
                if not ok:
                    continue
                R, _ = cv2.Rodrigues(rv)
                pc = (R @ pts3d.T + tv.reshape(3, 1)).T
                if np.any(pc[:, 2] <= 1.0):
                    continue
                pr = _project(pts3d, rv, tv, fl, cx, cy)
                rms = float(np.sqrt(np.mean(np.sum((pr - pts2d) ** 2, axis=1))))
                if best is None or rms < best[0]:
                    best = (rms, rv.reshape(3), tv.reshape(3), float(fl))
            except Exception:
                continue

    if best is None:
        raise RuntimeError("PnP initialization failed")

    _, rv0, tv0, fl0 = best
    if optimize_focal:
        x0 = np.concatenate([rv0, tv0, [math.log(fl0)]])
        lo = np.concatenate([rv0 - 0.8, tv0 - 80.0, [math.log(0.45 * w)]])
        hi = np.concatenate([rv0 + 0.8, tv0 + 80.0, [math.log(2.50 * w)]])
        sol = least_squares(
            lambda x: (_project(pts3d, x[:3], x[3:6], math.exp(x[6]), cx, cy) - pts2d).ravel(),
            x0, bounds=(lo, hi), loss="soft_l1", f_scale=4.0, max_nfev=300,
        )
        rv_opt, tv_opt, fl_opt = sol.x[:3], sol.x[3:6], float(math.exp(sol.x[6]))
    else:
        x0 = np.concatenate([rv0, tv0])
        sol = least_squares(
            lambda x: (_project(pts3d, x[:3], x[3:6], fl0, cx, cy) - pts2d).ravel(),
            x0, loss="soft_l1", f_scale=4.0, max_nfev=250,
        )
        rv_opt, tv_opt, fl_opt = sol.x[:3], sol.x[3:6], fl0

    R, _ = cv2.Rodrigues(rv_opt)
    Cw = -(R.T @ tv_opt)
    return rv_opt, tv_opt, R, Cw, fl_opt


def main():
    with open(MESH_LM_PATH) as f:
        mesh_lms = json.load(f)["landmarks"]
    with open(CAL_PATH) as f:
        cal = json.load(f)

    # Landmark annotations: fit_landmarks are used to fit PnP+focal; eval_landmarks are strictly withheld during fit.
    dev_specs = {
        "cam_block_a_aerial": {
            "image": "references/images/promo_3am/f_003.jpg",
            "f_init": 1800.0,
            "fit": {
                "A_SE_corner_base": (182.0, 578.0),
                "A_NE_corner_base": (1004.0, 578.0),
                "A_SE_corner_roof": (169.0, 389.0),
                "A_NE_corner_roof": (1010.0, 381.0),
                "A_Pav_S_eave":     (456.0, 382.0),
                "A_Pav_N_eave":     (728.0, 382.0),
                "A_Dome_apex":      (594.0, 304.0),
            },
            "eval": {
                "A_Pav_L3_soffit_S": (456.0, 434.0),
                "A_Pav_L3_soffit_N": (726.0, 434.0),
                "A_Dome_S_drum_top": (549.0, 338.0),
                "A_Dome_N_drum_top": (638.0, 338.0),
            },
        },
        "cam_block_a_4k": {
            "image": "references/images/official/fsm-photo-3.webp",
            "f_init": 3840.0,
            "fit": {
                "A_Pav_S_eave":          (1005.0, 517.0),
                "A_Pav_N_eave":          (2918.0, 515.0),
                "A_Pav_S_base":          (1072.0, 1785.0),
                "A_Pav_N_base":          (2854.0, 1785.0),
                "A_Dome_apex":           (1962.0, 336.0),
                "Court_Fountain_apex":   (1962.0, 1515.0),
                "A_Portal_S_cornice":    (1545.0, 926.0),
            },
            "eval": {
                "A_Pav_L3_soffit_S":     (1012.0, 882.0),
                "A_Pav_L3_soffit_N":     (2914.0, 882.0),
                "A_Portal_N_cornice":    (2380.0, 926.0),
                "A_Dome_S_drum_top":     (1785.0, 415.0),
                "A_Dome_N_drum_top":     (2145.0, 415.0),
            },
        },
        "cam_block_a_campus100": {
            "image": "references/images/official/campus-100.webp",
            "f_init": 1800.0,
            "fit": {
                "A_SE_corner_base":      (295.0, 810.0),
                "A_SE_corner_roof":      (295.0, 578.0),
                "A_NE_corner_roof":      (1208.0, 518.0),
                "A_Pav_S_eave":          (736.0, 540.0),
                "A_Pav_N_eave":          (1010.0, 528.0),
                "A_Pav_S_base":          (742.0, 772.0),
                "A_Dome_apex":           (812.0, 456.0),
            },
            "eval": {
                "A_SE_glass_wrap_bot":   (352.0, 682.0),
                "A_Pav_L3_soffit_S":     (736.0, 616.0),
                "A_Pav_L3_soffit_N":     (1008.0, 603.0),
                "A_Dome_S_drum_top":     (762.0, 495.0),
                "A_Dome_N_drum_top":     (864.0, 495.0),
            },
        },
        "cam_courtyard_px1": {
            "image": "references/images/tour_px1/f_001.jpg",
            "f_init": 950.0,
            "fit": {
                "A_NE_corner_base":      (1024.0, 468.0),
                "A_NE_corner_roof":      (1024.0, 244.0),
                "A_SE_corner_roof":      (776.0, 260.0),
                "A_Dome_apex":           (904.0, 184.0),
                "A_N_Portal_E_top":      (1102.0, 344.0),
                "A_N_Portal_W_top":      (1212.0, 340.0),
                "A_East_Landing_NE":     (824.0, 384.0),
            },
            "eval": {
                "A_Pav_N_eave":          (840.0, 250.0),
                "A_Pav_S_eave":          (804.0, 254.0),
                "Court_NE_Planter_W":    (580.0, 412.0),
                "Court_Fountain_apex":   (635.0, 392.0),
            },
        },
        "cam_block_a_axial_dev": {
            "image": "references/images/promo_3am/f_022.jpg",
            "f_init": 1200.0,
            "fit": {
                "A_Pav_S_eave":     (391.0, 138.0),
                "A_Pav_N_eave":     (855.0, 146.0),
                "A_Pav_N_base":     (830.0, 444.0),
                "A_Dome_apex":      (616.0, 84.0),
                "Court_Steps_Ave_S": (434.0, 608.0),
                "Court_Steps_Ave_N": (818.0, 608.0),
            },
            "eval": {
                "A_Pav_L3_soffit_S": (395.0, 224.0),
                "A_Pav_L3_soffit_N": (852.0, 232.0),
                "A_Portal_S_cornice": (522.0, 233.0),
                "A_Portal_N_cornice": (736.0, 234.0),
                "A_Dome_S_drum_top": (556.0, 118.0),
                "A_Dome_N_drum_top": (676.0, 118.0),
            },
        },
        "cam_courtyard_ab_dev": {
            "image": "references/images/walk_omh/f_013.jpg",
            "f_init": 640.0,
            "fit": {
                "A_SE_corner_roof": (276.0, 82.0),
                "A_Pav_S_eave":     (372.0, 124.0),
                "A_Pav_N_eave":     (420.0, 146.0),
                "A_Dome_apex":      (359.0, 107.0),
                "A_Pav_S_base":     (374.0, 232.0),
                "Court_SE_Amphi_N": (555.0, 260.0),
                "Court_Flagpole_top": (570.0, 198.0),
            },
            "eval": {
                "A_SE_glass_wrap_bot": (278.0, 168.0),
                "A_Pav_L3_soffit_S":   (372.0, 152.0),
                "A_NE_corner_roof":    (449.0, 162.0),
            },
        },
        "cam_courtyard_0w_top": {
            "image": "references/images/tour_0w/f_022.jpg",
            "f_init": 720.0,
            "fit": {
                "A_East_Landing_SE":    (278.0, 56.0),
                "A_East_Landing_NE":    (383.0, 54.0),
                "Court_Fountain_Rim_SE": (305.0, 224.0),
                "Court_Fountain_Rim_NE": (352.0, 224.0),
                "Court_Steps_Ave_S":    (312.0, 324.0),
                "Court_Steps_Ave_N":    (344.0, 322.0),
            },
            "eval": {
                "Court_Fountain_Rim_NW": (349.0, 186.0),
                "Court_NE_Planter_S":    (472.0, 212.0),
                "Court_NE_Planter_E":    (529.0, 265.0),
                "Court_NE_Planter_N":    (590.0, 212.0),
            },
        },
    }

    for cname, sp in dev_specs.items():
        im = cv2.imread(os.path.join(BASE_DIR, sp["image"]))
        h, w = im.shape[:2]
        fit_names = list(sp["fit"].keys())
        pts3d = np.array([mesh_lms[k]["world_xyz"] for k in fit_names], dtype=np.float64)
        pts2d = np.array([sp["fit"][k] for k in fit_names], dtype=np.float64)

        rv, tv, R, Cw, fl = solve_camera_pnp_lsq(pts3d, pts2d, w, h, sp["f_init"], optimize_focal=True)

        cx, cy = w * 0.5, h * 0.5
        pr_fit = _project(pts3d, rv, tv, fl, cx, cy)
        fit_lms = {}
        fit_errs = []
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
        eval_lms = {}
        eval_errs = []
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
        print(f"[Calib] {cname:22s}: f={fl*36/w:5.1f}mm C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.2f}) "
              f"FitRMS={fit_rms:5.2f}px ({100*fit_rms/w:4.2f}%W) | UnseenRMS={eval_rms:5.2f}px ({100*eval_rms/w:4.2f}%W)")

    with open(CAL_PATH, "w") as f:
        json.dump(cal, f, indent=2)
    print(f"Saved {len(cal)} calibrated cameras -> {CAL_PATH}")


if __name__ == "__main__":
    main()
