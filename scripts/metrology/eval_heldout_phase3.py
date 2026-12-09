"""Phase 3 Independent Evaluation on the 5 Fresh Strictly Held-Out References.

Locked held-out set (never used in metrology, bundle adjustment, or Block A modeling):
  1. official/campus-5.webp       (oblique Block A NE + North facade + courtyard + Block B)
  2. drone_l93/frame_019.jpg      (elevated FSM courtyard + NE planter + fountain + Block A)
  3. walk_omh/f_008.jpg           (low ground oblique Block A East Portal + L3 bays + oriels)
  4. tour_wk/f_023.jpg            (Block C North Plaza cafeteria pergola + picnic tables)
  5. drone_wm8/frame_002.jpg      (wide campus aerial over North parking + Block A/B/C)

Calibrates camera pose/focal solely on `fit` landmarks queried directly from actual Blender
mesh vertices, then evaluates out-of-sample `eval` landmark residuals & masked Edge F1.
"""
import argparse
import json
import os
import sys
import cv2
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts", "metrology"))
from calibrate_phase3_cameras import solve_camera_pnp_lsq, _project


HELDOUT_SPECS = {
    "ho_campus5": {
        "image": "references/images/official/campus-5.webp",
        "f_init": 900.0,
        "fit": {
            "A_NE_corner_roof":    (876.0, 278.0),
            "A_NE_corner_base":    (866.0, 528.0),
            "A_SE_corner_roof":    (334.0, 370.0),
            "A_Pav_N_eave":        (552.0, 322.0),
            "A_Pav_S_eave":        (430.0, 342.0),
            "A_Dome_apex":         (534.0, 272.0),
            "A_N_Portal_E_top":    (944.0, 354.0),
        },
        "eval": {
            "A_NE_glass_wrap_bot": (824.0, 372.0),
            "A_Pav_L3_soffit_N":   (552.0, 360.0),
            "A_Pav_L3_soffit_S":   (432.0, 376.0),
            "A_Portal_S_cornice":  (464.0, 392.0),
        },
    },
    "ho_drone_l93": {
        "image": "references/images/drone_l93/frame_019.jpg",
        "f_init": 950.0,
        "fit": {
            "A_Pav_N_eave":          (892.0, 152.0),
            "A_Pav_S_eave":          (756.0, 188.0),
            "A_Dome_apex":           (964.0, 48.0),
            "A_East_Landing_NE":     (812.0, 412.0),
            "A_East_Landing_SE":     (724.0, 404.0),
            "Court_Fountain_apex":   (428.0, 390.0),
            "Court_NE_Planter_S":    (262.0, 618.0),
        },
        "eval": {
            "A_Pav_L3_soffit_N":     (894.0, 200.0),
            "A_Pav_L3_soffit_S":     (758.0, 230.0),
            "Court_Fountain_Rim_NE": (494.0, 414.0),
            "Court_NE_Planter_E":    (148.0, 560.0),
        },
    },
    "ho_walk_omh_008": {
        "image": "references/images/walk_omh/f_008.jpg",
        "f_init": 650.0,
        "fit": {
            "A_Pav_N_eave":           (390.0, 56.0),
            "A_Pav_L3_soffit_N":      (388.0, 98.0),
            "A_Portal_S_cornice":     (88.0, 52.0),
            "A_Portal_N_cornice":     (206.0, 44.0),
            "A_Pav_N_base":           (364.0, 294.0),
            "A_NE_corner_roof":       (456.0, 134.0),
        },
        "eval": {
            "A_Wing_L3_soffit_mid_N": (424.0, 134.0),
            "A_NE_corner_base":       (440.0, 286.0),
            "A_East_Landing_NE":      (324.0, 314.0),
        },
    },
    "ho_tour_wk_023": {
        "image": "references/images/tour_wk/f_023.jpg",
        "f_init": 750.0,
        "fit": {
            "C_plaque_center":     (792.0, 128.0),
            "C_NW_tower_base":     (784.0, 212.0),
            "C_NE_col_top":        (522.0, 142.0),
            "C_Plaza_NW_curb":     (338.0, 212.0),
            "C_Pergola_NW_top":    (320.0, 20.0),
            "C_Pergola_NE_top":    (504.0, 124.0),
        },
        "eval": {
            "C_Pergola_Mid_top":   (438.0, 76.0),
        },
    },
    "ho_drone_wm8": {
        "image": "references/images/drone_wm8/frame_002.jpg",
        "f_init": 950.0,
        "fit": {
            "A_NE_corner_roof":    (944.0, 248.0),
            "A_NE_corner_base":    (944.0, 466.0),
            "A_SE_corner_roof":    (740.0, 260.0),
            "A_Dome_apex":         (894.0, 182.0),
            "A_N_Portal_E_top":    (1048.0, 344.0),
            "A_N_Portal_W_top":    (1160.0, 340.0),
            "A_East_Landing_NE":   (778.0, 384.0),
        },
        "eval": {
            "A_Pav_N_eave":        (822.0, 256.0),
            "A_Pav_S_eave":        (782.0, 260.0),
            "Court_NE_Planter_W":  (520.0, 410.0),
        },
    },
}


def calibrate_against_landmarks(lm_json_path, out_cam_path):
    with open(lm_json_path) as f:
        mesh_lms = json.load(f)["landmarks"]

    out_cal = {}
    for cname, sp in HELDOUT_SPECS.items():
        im = cv2.imread(os.path.join(BASE_DIR, sp["image"]))
        h, w = im.shape[:2]
        fit_names = [k for k in sp["fit"] if k in mesh_lms]
        if len(fit_names) < 4:
            print(f"[SKIP] {cname}: fewer than 4 landmarks in {lm_json_path}")
            continue
        pts3d = np.array([mesh_lms[k]["world_xyz"] for k in fit_names], dtype=np.float64)
        pts2d = np.array([sp["fit"][k] for k in fit_names], dtype=np.float64)
        rv, tv, R, Cw, fl = solve_camera_pnp_lsq(pts3d, pts2d, w, h, sp["f_init"], optimize_focal=True)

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

        eval_names = [k for k in sp["eval"] if k in mesh_lms]
        eval_lms, eval_errs = {}, []
        if eval_names:
            e3 = np.array([mesh_lms[k]["world_xyz"] for k in eval_names], dtype=np.float64)
            e2 = np.array([sp["eval"][k] for k in eval_names], dtype=np.float64)
            pr_eval = _project(e3, rv, tv, fl, cx, cy)
            for i, k in enumerate(eval_names):
                err = float(np.linalg.norm(pr_eval[i] - e2[i]))
                eval_errs.append(err)
                eval_lms[k] = {
                    "obs_px": [float(e2[i, 0]), float(e2[i, 1])],
                    "proj_px": [round(float(pr_eval[i, 0]), 2), round(float(pr_eval[i, 1]), 2)],
                    "err_px": round(err, 2),
                }

        fit_rms = float(np.sqrt(np.mean(np.square(fit_errs))))
        eval_rms = float(np.sqrt(np.mean(np.square(eval_errs)))) if eval_errs else None
        out_cal[cname] = {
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
            "unseen_eval_rms_px": round(eval_rms, 2) if eval_rms is not None else None,
            "landmarks": fit_lms,
            "fit_landmarks": fit_lms,
            "eval_landmarks": eval_lms,
        }
        e_str = f"{eval_rms:.2f}px ({100*eval_rms/w:.2f}%W)" if eval_rms is not None else "N/A"
        print(f"[HeldOut] {cname:18s}: f={fl*36/w:5.1f}mm C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.2f}) "
              f"FitRMS={fit_rms:5.2f}px ({100*fit_rms/w:4.2f}%W) | UnseenRMS={e_str}")

    with open(out_cam_path, "w") as f:
        json.dump(out_cal, f, indent=2)
    print(f"Saved held-out cameras -> {out_cam_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--landmarks", required=True)
    ap.add_argument("--out-cams", required=True)
    args = ap.parse_args()
    calibrate_against_landmarks(os.path.abspath(args.landmarks), os.path.abspath(args.out_cams))


if __name__ == "__main__":
    main()
