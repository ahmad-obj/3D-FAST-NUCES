"""Held-Out Phase 5 Block C Evaluation Suite (Strictly Frozen Geometry Pose + F1 Check).

Calibrates camera pose & focal length ONLY on 5 reserved Block C / CS Lawn held-out views
never used to tune Pass 1 or Pass 2 geometry:
  1. ho_c_25hd      : references/images/official/25hd.webp (North-East oblique from basketball court)
  2. ho_c_campus1   : references/images/official/campus-1.webp (4K Block C+D; masks out Block D!)
  3. ho_c_wm8_022   : references/images/drone_wm8/frame_022.jpg (Elevated Block C East + CS Lawn + Banyan)
  4. ho_c_omh_015   : references/images/walk_omh/f_015.jpg (Ground Cafeteria Plaza + pergola + SE gazebo)
  5. ho_c_students1 : references/images/official/students-1.webp (Pre-pergola Block C central North facade)

Outputs `measurements/heldout_cameras_phase5.json` with FitRMS and UnseenRMS.
"""
import json
import math
import os
import sys
import cv2
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts", "metrology"))
from scipy.optimize import least_squares
from core.gis_loader import uv_to_xy
from calibrate_phase5_cameras import _look_at_rvec_tvec, project_pts, solve_single_camera

HO_CAMS_P5_PATH = os.path.join(BASE_DIR, "measurements", "heldout_cameras_phase5.json")
MESH_LM_P5_PATH = os.path.join(BASE_DIR, "validation", "mesh_landmarks_phase5.json")


def main():
    with open(MESH_LM_P5_PATH) as f:
        mesh_lms = json.load(f)["landmarks"]

    # Held-out specs: every camera splits independent fit landmarks vs unseen evaluation landmarks.
    ho_specs = {
        "ho_c_25hd": {
            "image": "references/images/official/25hd.webp",
            "f_init": 1350.0,
            "min_z": 1.5,
            "max_z": 8.0,
            "allow_k1": False,
            "pos_hint": [*uv_to_xy(35.0, -5.0), 2.5],
            "exclude_mask_objs": [],
            "fit": {
                "C_Penthouse_NE_Canopy": (118.0, 62.0),
                "C_Penthouse_NE_Roof":   (136.0, 36.0),
                "C_NE_Tower_Outer_Top":  (118.0, 102.0),
                "C_NE_Tower_Inner_Top":  (212.0, 110.0),
                "C_Fin_Bay12_Top":       (350.0, 145.0),
                "C_Fin_Bay6_Top":        (602.0, 188.0),
                "C_NW_Tower_Inner_Top":  (776.0, 216.0),
                "C_NW_Tower_Outer_Top":  (838.0, 224.0),
                "C_L4_Cornice_NW":       (844.0, 365.0),
            },
            "eval": {
                "C_Fin_Bay0_Top":        (702.0, 204.0),
                "C_Penthouse_NW_Canopy": (842.0, 198.0),
            },
        },
        "ho_c_campus1": {
            "image": "references/images/official/campus-1.webp",
            "f_init": 4800.0,
            "min_z": 15.0,
            "max_z": 95.0,
            "allow_k1": False,
            "pos_hint": [*uv_to_xy(90.0, 50.0), 38.0],
            "exclude_mask_objs": ["Block_D_Computing"],
            "fit": {
                "C_Penthouse_NE_Canopy": (3462.0, 424.0),
                "C_NE_Tower_Outer_Top":  (3456.0, 488.0),
                "C_NE_Tower_Inner_Top":  (3692.0, 488.0),
                "C_L4_Cornice_NE":       (3452.0, 1006.0),
                "C_L3_Canopy_NE_E":      (3412.0, 1272.0),
                "C_NE_col_top":          (3686.0, 1554.0),
                "C_G1_Fascia_NE":        (3462.0, 1546.0),
            },
            "eval": {
                "C_L2_Canopy_NE":        (3688.0, 1468.0),
                "C_Penthouse_NE_Roof":   (3576.0, 424.0),
            },
        },
        "ho_c_wm8_022": {
            "image": "references/images/drone_wm8/frame_022.jpg",
            "f_init": 950.0,
            "min_z": 18.0,
            "max_z": 120.0,
            "allow_k1": True,
            "pos_hint": [*uv_to_xy(60.0, 35.0), 34.0],
            "exclude_mask_objs": [],
            "fit": {
                "C_Penthouse_NE_Canopy": (98.0, 260.0),
                "C_NE_Tower_Outer_Top":  (98.0, 286.0),
                "C_Fin_Bay12_Top":       (140.0, 290.0),
                "C_NW_Tower_Outer_Top":  (214.0, 294.0),
                "C_L4_Cornice_NE":       (92.0, 410.0),
                "C_L4_Cornice_NW":       (214.0, 386.0),
                "A_Dome_apex":           (720.0, 326.0),
                "B_Domelet_North_apex":  (448.0, 360.0),
                "A_NE_corner_roof":      (860.0, 376.0),
            },
            "eval": {
                "C_Lawn_Banyan_Center":  (462.0, 526.0),
                "C_NW_tower_base":       (216.0, 560.0),
            },
        },
        "ho_c_omh_015": {
            "image": "references/images/walk_omh/f_015.jpg",
            "f_init": 750.0,
            "min_z": 1.4,
            "max_z": 2.4,
            "allow_k1": False,
            "north_cs_lawn_init": [*uv_to_xy(-73.5, -52.8), 1.75],
            "look_at_target": [*uv_to_xy(-15.0, -44.0), 3.6],
            "pos_box_m": 10.0,
            "exclude_mask_objs": [],
            "fit": {
                "C_Pergola_Mid_top":     (413.0, 94.0),
                "C_Pergola_NE_top":      (512.0, 127.0),
                "C_Lawn_Gazebo_SE_Apex": (402.0, 156.0),
                "C_Plaza_NE_Corner":     (518.0, 226.0),
                "C_NE_col_top":          (633.0, 50.0),
            },
            "eval": {
                "C_G1_Fascia_NE":        (636.0, 68.0),
            },
        },
        "ho_c_students1": {
            "image": "references/images/official/students-1.webp",
            "f_init": 1250.0,
            "min_z": 1.2,
            "max_z": 3.5,
            "allow_k1": False,
            "north_cs_lawn_init": [*uv_to_xy(-40.8, 28.0), 1.7],
            "exclude_mask_objs": [],
            "fit": {
                "C_G1_Fascia_Mid":       (396.0, 166.0),
                "C_G1_Fascia_NW":        (792.0, 178.0),
                "C_NW_col_top":          (754.0, 166.0),
                "C_NE_col_top":          (26.0, 168.0),
                "C_L2_Canopy_NW":        (754.0, 110.0),
                "C_L3_Canopy_NW_W":      (794.0, 18.0),
            },
            "eval": {
                "C_L2_Canopy_NE":        (28.0, 112.0),
            },
        },
    }

    cal = {}
    for cname, sp in ho_specs.items():
        im = cv2.imread(os.path.join(BASE_DIR, sp["image"]))
        if im is None:
            raise FileNotFoundError(sp["image"])
        h, w = im.shape[:2]
        fit_names = list(sp["fit"].keys())
        pts3d = np.array([mesh_lms[k]["world_xyz"] for k in fit_names], dtype=np.float64)
        pts2d = np.array([sp["fit"][k] for k in fit_names], dtype=np.float64)

        cx, cy = w * 0.5, h * 0.5
        if sp.get("north_cs_lawn_init") is not None:
            cp0 = np.array(sp["north_cs_lawn_init"], dtype=np.float64)
            tgt0 = np.array(sp.get("look_at_target") or [*uv_to_xy(-40.8, -55.0), 4.5], dtype=np.float64)
            rv0, _ = _look_at_rvec_tvec(cp0, tgt0)
            x0 = np.array(rv0.tolist() + cp0.tolist() + [math.log(sp["f_init"])], dtype=np.float64)
            pbox = float(sp.get("pos_box_m", 45.0))
            lo = np.array((rv0 - 0.8).tolist() + (cp0 - pbox).tolist() + [math.log(350.0)], dtype=np.float64)
            hi = np.array((rv0 + 0.8).tolist() + (cp0 + pbox).tolist() + [math.log(2400.0)], dtype=np.float64)
            lo[5], hi[5] = sp["min_z"], sp["max_z"]

            def _rfn(x):
                Rm, _ = cv2.Rodrigues(x[:3])
                tv_ = -(Rm @ x[3:6])
                return (project_pts(pts3d, x[:3], tv_, math.exp(x[6]), cx, cy) - pts2d).ravel()

            sol = least_squares(_rfn, x0, bounds=(lo, hi), loss="soft_l1", f_scale=4.0, max_nfev=600)
            rv = sol.x[:3]
            Cw = sol.x[3:6]
            fl = math.exp(sol.x[6])
            R, _ = cv2.Rodrigues(rv)
            tv = -(R @ Cw)
            k1_diag = None
        else:
            rv, tv, R, Cw, fl, k1_diag = solve_single_camera(
                pts3d, pts2d, w, h, sp["f_init"],
                min_z=sp.get("min_z", 1.2), max_z=sp.get("max_z", 220.0),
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
        cal[cname] = {
            "image": sp["image"],
            "width": w,
            "height": h,
            "focal_px": round(fl, 2),
            "focal_35mm_equiv": round(fl * 36.0 / w, 2),
            "cx": cx,
            "cy": cy,
            "k1_radial_diag": k1_diag,
            "rvec": [float(v) for v in rv],
            "tvec": [float(v) for v in tv],
            "R_world_to_cam": [[float(x) for x in row] for row in R],
            "cam_pos_world_xyz": [round(float(x), 3) for x in Cw],
            "exclude_mask_objs": sp.get("exclude_mask_objs", []),
            "reproj_rms_px": round(fit_rms, 2),
            "reproj_max_px": round(max(fit_errs), 2),
            "unseen_eval_rms_px": round(eval_rms, 2),
            "unseen_eval_max_px": round(max(eval_errs), 2),
            "landmarks": fit_lms,
            "fit_landmarks": fit_lms,
            "eval_landmarks": eval_lms,
        }
        print(f"[HeldOut P5] {cname:16s}: f={fl*36/w:5.1f}mm C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.2f}) "
              f"FitRMS={fit_rms:5.2f}px ({100*fit_rms/w:4.2f}%W) | UnseenRMS={eval_rms:5.2f}px ({100*eval_rms/w:4.2f}%W) k1={k1_diag}")

    os.makedirs(os.path.dirname(HO_CAMS_P5_PATH), exist_ok=True)
    with open(HO_CAMS_P5_PATH, "w") as f:
        json.dump(cal, f, indent=2)
    print(f"Saved {len(cal)} Phase 5 held-out cameras -> {HO_CAMS_P5_PATH}")


if __name__ == "__main__":
    main()
