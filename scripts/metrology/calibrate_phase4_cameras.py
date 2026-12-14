"""Calibrate Phase 4 Block B Development Cameras strictly from actual Blender mesh landmarks.

Outputs `measurements/calibrated_cameras_phase4.json` without touching Phase 3's
`measurements/calibrated_cameras.json` or the 5 locked Block B held-out references
(`drone_wm8/frame_004`, `0w_b_17`, `omh_b_12`, `drone_l93/frame_003`, `0w_b_18`).
"""
import json
import math
import os
import sys
import cv2
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts", "metrology"))
from scipy.optimize import least_squares
from calibrate_phase3_cameras import _project

CAL_P4_PATH = os.path.join(BASE_DIR, "measurements", "calibrated_cameras_phase4.json")
MESH_LM_P4_PATH = os.path.join(BASE_DIR, "validation", "mesh_landmarks_phase4.json")


def solve_camera_pnp_lsq(pts3d, pts2d, w, h, f_init, optimize_focal=True, min_cam_z=1.1, max_cam_z=220.0):
    """PnP + bounded soft-L1 least-squares focal & pose solver with wide FOV bounds."""
    cx, cy = w * 0.5, h * 0.5
    best = None
    for fl in (f_init * 0.45, f_init * 0.65, f_init * 0.85, f_init, f_init * 1.25, f_init * 1.6):
        K = np.array([[fl, 0.0, cx], [0.0, fl, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        for flag in (cv2.SOLVEPNP_EPNP, cv2.SOLVEPNP_SQPNP, cv2.SOLVEPNP_ITERATIVE):
            try:
                ok, rv, tv = cv2.solvePnP(pts3d, pts2d, K, None, flags=flag)
                if not ok:
                    continue
                R, _ = cv2.Rodrigues(rv)
                pc = (R @ pts3d.T + tv.reshape(3, 1)).T
                cw_test = -(R.T @ tv.reshape(3))
                if np.any(pc[:, 2] <= 1.0) or cw_test[2] < 0.5:
                    continue
                pr = _project(pts3d, rv, tv, fl, cx, cy)
                rms = float(np.sqrt(np.mean(np.sum((pr - pts2d) ** 2, axis=1))))
                if best is None or rms < best[0]:
                    best = (rms, rv.reshape(3), tv.reshape(3), float(fl))
            except Exception:
                continue
    if best is None and len(pts3d) >= 4:
        # Fallback RANSAC / unconstrained EPnP if tight filter rejected init
        K = np.array([[f_init, 0.0, cx], [0.0, f_init, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        ok, rv, tv, _ = cv2.solvePnPRansac(pts3d, pts2d, K, None)
        if ok:
            best = (999.0, rv.reshape(3), tv.reshape(3), float(f_init))
    if best is None:
        raise RuntimeError("PnP initialization failed")
    _, rv0, tv0, fl0 = best
    R0, _ = cv2.Rodrigues(rv0)
    cw0 = -(R0.T @ tv0)
    cw0[2] = min(max_cam_z - 0.1, max(min_cam_z + 0.05, float(cw0[2])))
    if optimize_focal:
        f_lo = math.log(min(0.32 * w, fl0 * 0.85))
        f_hi = math.log(max(3.20 * w, fl0 * 1.15))
        x0 = np.concatenate([rv0, cw0, [math.log(fl0)]])
        lo = np.concatenate([rv0 - 1.2, cw0 - 120.0, [f_lo]])
        hi = np.concatenate([rv0 + 1.2, cw0 + 120.0, [f_hi]])
        lo[5] = min_cam_z  # never allow camera underground
        hi[5] = max_cam_z
        def _res(x):
            Rm, _ = cv2.Rodrigues(x[:3])
            tv_x = -(Rm @ x[3:6])
            return (_project(pts3d, x[:3], tv_x, math.exp(x[6]), cx, cy) - pts2d).ravel()
        sol = least_squares(_res, x0, bounds=(lo, hi), loss="soft_l1", f_scale=4.0, max_nfev=400)
        rv_opt = sol.x[:3]
        Cw = sol.x[3:6]
        R, _ = cv2.Rodrigues(rv_opt)
        tv_opt = -(R @ Cw)
        fl_opt = float(math.exp(sol.x[6]))
    else:
        rv_opt, tv_opt, fl_opt = rv0, tv0, fl0
        R, _ = cv2.Rodrigues(rv_opt)
        Cw = -(R.T @ tv_opt)
    return rv_opt, tv_opt, R, Cw, fl_opt


def main():
    with open(MESH_LM_P4_PATH) as f:
        mesh_lms = json.load(f)["landmarks"]

    dev_specs = {
        "cam_b_fse2": {
            "image": "references/images/official/fse-photo-2.webp",
            "f_init": 4800.0,
            "min_cam_z": 4.2,
            "max_cam_z": 9.5,
            "fit": {
                "B_Ch_Portal_N_cornice": (2250.0, 1188.0),
                "B_Ch_Portal_E_cornice": (1375.0, 1228.0),
                "B_Ch_Portal_Crown_N":   (2165.0, 1192.0),
                "B_Ch_Portal_Crown_E":   (1485.0, 1228.0),
                "B_Dome_apex":           (2015.0, 598.0),
                "B_E_Wing_mid_L1":       (460.0, 1535.0),
                "B_NStair_S_cornice":    (2570.0, 975.0),
            },
            "eval": {
                "B_Dome_drum_NE":        (2050.0, 825.0),
                "B_NStair_N_cornice":    (3120.0, 1030.0),
            },
        },
        "cam_b_px1_005": {
            "image": "references/images/tour_px1/f_005.jpg",
            "f_init": 950.0,
            "fit": {
                "B_Ch_Portal_N_cornice": (832.0, 198.0),
                "B_Ch_Portal_E_cornice": (458.0, 198.0),
                "B_Ch_Portal_base_N":    (792.0, 558.0),
                "B_Ch_Portal_base_E":    (496.0, 558.0),
                "B_E_Wing_mid_L1":       (250.0, 322.0),
                "B_N_Wing_mid_L1":       (1030.0, 322.0),
                "B_Fount_apex":          (645.0, 622.0),
            },
            "eval": {
                "B_Dome_apex":           (645.0, 36.0),
                "B_Fount_Rim_NE":        (645.0, 710.0),
                "B_Fount_Rim_SW":        (645.0, 646.0),
            },
        },
        "cam_b_3am_010": {
            "image": "references/images/promo_3am/f_010.jpg",
            "f_init": 950.0,
            "fit": {
                "B_NStair_S_cornice":    (886.0, 250.0),
                "B_NStair_N_cornice":    (1048.0, 232.0),
                "B_NStair_N_base":       (1046.0, 560.0),
                "B_EStair_W_cornice":    (212.0, 260.0),
                "B_EStair_E_cornice":    (62.0, 250.0),
                "B_EStair_E_base":       (70.0, 502.0),
                "B_Ch_Portal_N_cornice": (714.0, 252.0),
                "B_Ch_Portal_E_cornice": (484.0, 254.0),
                "B_Fount_apex":          (512.0, 480.0),
            },
            "eval": {
                "B_Dome_apex":           (606.0, 114.0),
                "B_NStair_S_base":       (890.0, 495.0),
                "B_EStair_W_base":       (215.0, 475.0),
                "B_Ch_Portal_base_N":    (694.0, 464.0),
            },
        },
        "cam_b_6p8_009": {
            "image": "references/images/walk_6p8/f_009.jpg",
            "f_init": 640.0,
            "fit": {
                "B_NStair_S_cornice":    (606.0, 134.0),
                "B_NStair_N_cornice":    (724.0, 114.0),
                "B_NStair_N_base":       (715.0, 286.0),
                "B_EStair_W_cornice":    (266.0, 132.0),
                "B_EStair_E_cornice":    (156.0, 122.0),
                "B_Corner_NE_East_base": (35.0, 285.0),
                "B_Corner_NE_North_base":(818.0, 286.0),
            },
            "eval": {
                "B_Dome_apex":           (434.0, 108.0),
                "B_Ch_Portal_N_cornice": (492.0, 162.0),
                "B_Ch_Portal_E_cornice": (378.0, 162.0),
                "B_Fount_apex":          (424.0, 276.0),
            },
        },
        "cam_b_0w_028": {
            "image": "references/images/tour_0w/f_028.jpg",
            "f_init": 440.0,
            "fit": {
                "B_EStair_E_cornice":    (185.0, 38.0),
                "B_EStair_W_cornice":    (272.0, 52.0),
                "B_EStair_E_base":       (198.0, 162.0),
                "B_EStair_W_base":       (282.0, 178.0),
                "B_Ch_Portal_E_cornice": (426.0, 62.0),
                "B_Ch_Portal_N_cornice": (565.0, 82.0),
                "B_E_Wing_mid_L1":       (355.0, 92.0),
                "B_Fount_apex":          (334.0, 296.0),
            },
            "eval": {
                "B_Ch_Portal_Crown_E":   (448.0, 66.0),
                "B_Fount_Rim_NE":        (352.0, 342.0),
                "B_Fount_Rim_SW":        (315.0, 276.0),
            },
        },
        "cam_b_west_04": {
            "image": "references/images/p4_extract/6p8_west_04_t425.0.jpg",
            "f_init": 680.0,
            "min_cam_z": 37.5,
            "fit": {
                "B_Corner_SE_roof":      (166.0, 424.0),
                "B_Domelet_SE_apex":     (188.0, 376.0),
                "B_Corner_NE_East_roof": (488.0, 412.0),
                "B_Domelet_East_apex":   (495.0, 368.0),
                "B_NStair_S_cornice":    (636.0, 224.0),
                "B_NStair_N_cornice":    (698.0, 224.0),
                "B_Dome_apex":           (500.0, 192.0),
                "B_Fount_apex":          (633.0, 344.0),
            },
            "eval": {
                "B_Ch_Portal_N_cornice": (526.0, 232.0),
                "B_BC_Bridge_roof_W":    (392.0, 415.0),
            },
        },
        "cam_b_solar_008": {
            "image": "references/images/solar_bq/f_008.jpg",
            "f_init": 620.0,
            "fit": {
                "B_Corner_SW_roof":      (124.0, 304.0),
                "B_Corner_SW_base":      (132.0, 344.0),
                "B_Corner_SE_roof":      (500.0, 286.0),
                "B_Corner_SE_base":      (494.0, 342.0),
                "B_Corner_NE_East_roof": (502.0, 224.0),
                "B_Dome_apex":           (285.0, 192.0),
                "A_Dome_apex":           (282.0, 56.0),
                "B_BC_Bridge_roof_W":    (506.0, 254.0),
            },
            "eval": {
                "B_Fount_apex":          (390.0, 128.0),
                "B_Domelet_North_apex":  (278.0, 125.0),
                "B_Planter_E":           (398.0, 74.0),
            },
        },
        "cam_b_0w_b15": {
            "image": "references/images/p4_extract/0w_b_15_t065.0.jpg",
            "f_init": 520.0,
            "fit": {
                "B_NStair_S_cornice":     (112.0, 206.0),
                "B_NStair_N_cornice":     (218.0, 212.0),
                "B_Corner_NE_North_roof": (322.0, 195.0),
                "B_Domelet_North_apex":   (328.0, 180.0),
                "A_SE_corner_roof":       (460.0, 122.0),
                "A_SE_glass_wrap_bot":    (462.0, 232.0),
                "A_SE_corner_base":       (468.0, 344.0),
                "B_N_EndBay_E_L1":        (285.0, 236.0),
            },
            "eval": {
                "B_NStair_N_L1":          (215.0, 292.0),
                "B_Corner_NE_North_L1":   (320.0, 240.0),
            },
        },
        "cam_b_omh_010": {
            "image": "references/images/walk_omh/f_010.jpg",
            "f_init": 480.0,
            "fit": {
                "B_Corner_NE_East_base": (46.0, 200.0),
                "B_EStair_E_base":       (146.0, 186.0),
                "B_EStair_W_base":       (236.0, 192.0),
                "B_E_Wing_mid_L1":       (405.0, 56.0),
                "B_Ch_Portal_base_E":    (580.0, 180.0),
                "B_Fount_apex":          (435.0, 152.0),
            },
            "eval": {
                "B_Fount_Rim_NE":        (380.0, 222.0),
                "B_Fount_Rim_SW":        (490.0, 222.0),
            },
        },
        "cam_b_p2_omh_011": {
            "image": "references/images/walk_omh/f_011.jpg",
            "f_init": 520.0,
            "min_cam_z": 3.4,
            "fit": {
                "B_Ch_Portal_base_E":    (276.0, 252.0),
                "B_Ch_Portal_base_N":    (582.0, 232.0),
                "B_Ch_Portal_L2_E":      (278.0, 8.0),
                "B_Ch_Door_bot_E":       (378.0, 250.0),
                "B_Ch_Door_bot_N":       (494.0, 244.0),
                "B_Ch_Door_top_E":       (350.0, 34.0),
                "B_Ch_Door_top_N":       (470.0, 24.0),
            },
            "eval": {
                "B_Ch_Portal_L1_E":      (278.0, 86.0),
                "B_Ch_Portal_L1_N":      (555.0, 58.0),
            },
        },
        "cam_b_p2_0w_011": {
            "image": "references/images/tour_0w/f_011.jpg",
            "f_init": 480.0,
            "min_cam_z": 3.4,
            "max_cam_z": 6.5,
            "fit": {
                "B_NStair_S_cornice":    (205.0, 38.0),
                "B_NStair_N_cornice":    (295.0, 54.0),
                "B_NStair_S_L1":         (215.0, 165.0),
                "B_NStair_N_L1":         (298.0, 175.0),
                "B_NStair_N_base":       (298.0, 336.0),
                "B_Corner_NE_North_roof":(388.0, 28.0),
                "B_N_EndBay_E_L1":       (392.0, 138.0),
                "A_SE_glass_wrap_bot":   (465.0, 160.0),
                "A_SE_corner_base":      (468.0, 260.0),
            },
            "eval": {
                "B_Domelet_North_apex":  (418.0, 16.0),
                "A_SE_corner_roof":      (465.0, 62.0),
            },
        },
        "cam_b_p2_solar_007": {
            "image": "references/images/solar_bq/f_007.jpg",
            "f_init": 540.0,
            "min_cam_z": 3.4,
            "max_cam_z": 7.5,
            "fit": {
                "B_NStair_S_base":       (308.0, 355.0),
                "B_NStair_N_cornice":    (388.0, 42.0),
                "B_NStair_N_L1":         (392.0, 182.0),
                "B_NStair_N_base":       (392.0, 338.0),
                "B_Corner_NE_North_roof":(425.0, 42.0),
                "B_N_EndBay_E_L1":       (408.0, 140.0),
                "A_SE_corner_roof":      (465.0, 58.0),
                "A_SE_corner_base":      (476.0, 250.0),
            },
            "eval": {
                "A_SE_glass_wrap_bot":   (472.0, 148.0),
            },
        },
    }

    cal = {}
    for cname, sp in dev_specs.items():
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
        print(f"[Calib P4] {cname:18s}: f={fl*36/w:5.1f}mm C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.2f}) "
              f"FitRMS={fit_rms:5.2f}px ({100*fit_rms/w:4.2f}%W) | UnseenRMS={eval_rms:5.2f}px ({100*eval_rms/w:4.2f}%W)")

    with open(CAL_P4_PATH, "w") as f:
        json.dump(cal, f, indent=2)
    print(f"Saved {len(cal)} Phase 4 cameras -> {CAL_P4_PATH}")


if __name__ == "__main__":
    main()
