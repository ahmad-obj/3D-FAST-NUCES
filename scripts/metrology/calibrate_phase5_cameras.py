#!/usr/bin/env python3
"""Phase 5 Camera Calibration for Block C & CS Lawn Development Views.

Calibrates 9 development reference cameras strictly from actual Blender mesh-derived
landmarks (`validation/mesh_landmarks_phase5.json`), splitting fit landmarks and
held-back unseen verification landmarks for every camera.

Also evaluates wide-angle lens distortion (k1) sensitivity honestly per Section 13.1
while exporting Blender-ready pinhole parameters to `measurements/calibrated_cameras_phase5.json`.
"""
import argparse
import json
import math
import os
import sys
import cv2
import numpy as np
from scipy.optimize import least_squares

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
M_LMS = os.path.join(BASE_DIR, "validation", "mesh_landmarks_phase5.json")
OUT_JSON = os.path.join(BASE_DIR, "measurements", "calibrated_cameras_phase5.json")


def project_pts(pts3d, rvec, tvec, f, cx, cy, k1=0.0):
    K = np.array([[f, 0.0, cx], [0.0, f, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    dist = np.array([k1, 0.0, 0.0, 0.0], dtype=np.float64) if abs(k1) > 1e-9 else None
    pr, _ = cv2.projectPoints(pts3d.reshape(-1, 1, 3), rvec, tvec, K, dist)
    return pr.reshape(-1, 2)


def _look_at_rvec_tvec(cam_pos, target):
    fwd = (target - cam_pos)
    fwd = fwd / max(1e-8, float(np.linalg.norm(fwd)))
    up_w = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(fwd, up_w)
    right = right / max(1e-8, float(np.linalg.norm(right)))
    cam_down = np.cross(fwd, right)
    R = np.vstack([right, cam_down, fwd])
    rv, _ = cv2.Rodrigues(R)
    tv = -(R @ cam_pos)
    return rv.reshape(3), tv.reshape(3)


def solve_single_camera(pts3_fit, pts2_fit, w, h, f_init, min_z=1.5, max_z=220.0, allow_k1=False, pos_hint=None):
    cx, cy = w * 0.5, h * 0.5
    cands = []
    for fl in (f_init * 0.65, f_init * 0.85, f_init, f_init * 1.2, f_init * 1.5):
        K = np.array([[fl, 0.0, cx], [0.0, fl, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        for flag in (cv2.SOLVEPNP_EPNP, cv2.SOLVEPNP_SQPNP, cv2.SOLVEPNP_ITERATIVE):
            try:
                ok, rv, tv = cv2.solvePnP(pts3_fit, pts2_fit, K, None, flags=flag)
                if not ok:
                    continue
                R, _ = cv2.Rodrigues(rv)
                pc = (R @ pts3_fit.T + tv.reshape(3, 1)).T
                cw = -(R.T @ tv.reshape(3))
                if np.any(pc[:, 2] <= 0.8) or cw[2] < min_z * 0.5:
                    continue
                pr = project_pts(pts3_fit, rv, tv, fl, cx, cy)
                rms = float(np.sqrt(np.mean(np.sum((pr - pts2_fit) ** 2, axis=1))))
                cands.append((rms, rv.reshape(3), tv.reshape(3), float(fl), cw))
            except Exception:
                continue
    if pos_hint is not None:
        cp = np.array(pos_hint, dtype=np.float64)
        tgt = np.mean(pts3_fit, axis=0)
        rv_h, tv_h = _look_at_rvec_tvec(cp, tgt)
        cands.append((999.0, rv_h, tv_h, float(f_init), cp))
    if pos_hint is not None:
        # Prefer candidates in the right octant (within 95m of pos_hint) or fallback to look_at hint
        near = [c for c in cands if float(np.linalg.norm(c[4] - np.array(pos_hint))) < 95.0]
        if near:
            best = min(near, key=lambda c: c[0])
        else:
            best = cands[-1]
    else:
        if not cands:
            raise RuntimeError("PnP initialization failed")
        best = min(cands, key=lambda c: c[0])
    _, rv0, tv0, fl0, _ = best
    R0, _ = cv2.Rodrigues(rv0)
    cw0 = -(R0.T @ tv0)
    cw0[2] = max(min_z + 0.05, min(max_z - 0.05, float(cw0[2])))

    def _refine(with_k1=False):
        x0 = np.array(rv0.tolist() + cw0.tolist() + [math.log(fl0)] + ([0.0] if with_k1 else []), dtype=np.float64)
        lo = np.array((rv0 - 0.85).tolist() + (cw0 - 75.0).tolist() + [math.log(fl0 * 0.50)] + ([-0.25] if with_k1 else []), dtype=np.float64)
        hi = np.array((rv0 + 0.85).tolist() + (cw0 + 75.0).tolist() + [math.log(fl0 * 1.85)] + ([0.25] if with_k1 else []), dtype=np.float64)
        lo[5] = min_z
        hi[5] = max_z

        def res_fn(x):
            rv = x[:3]
            cw = x[3:6]
            fl = math.exp(x[6])
            k1 = x[7] if with_k1 else 0.0
            Rm, _ = cv2.Rodrigues(rv)
            tv = -(Rm @ cw)
            pr = project_pts(pts3_fit, rv, tv, fl, cx, cy, k1=k1)
            return (pr - pts2_fit).ravel()

        sol = least_squares(res_fn, x0, bounds=(lo, hi), loss="soft_l1", f_scale=4.0 * (w / 1280.0), max_nfev=600)
        rv = sol.x[:3]
        cw = sol.x[3:6]
        fl = math.exp(sol.x[6])
        k1 = float(sol.x[7]) if with_k1 else 0.0
        Rm, _ = cv2.Rodrigues(rv)
        tv = -(Rm @ cw)
        return rv, tv, Rm, cw, fl, k1

    rv, tv, Rm, cw, fl, _ = _refine(with_k1=False)
    k1_diag = None
    if allow_k1:
        _, _, _, _, fl_k, k1_val = _refine(with_k1=True)
        k1_diag = round(k1_val, 5)
    return rv, tv, Rm, cw, fl, k1_diag


# Verified Phase 5 Development Cameras (pixel observations strictly matching Phase 5 mesh landmarks)
DEV_CAMERAS = {
    "cam_c_wm8_020": {
        "image": "references/images/drone_wm8/frame_020.jpg",
        "f_init": 1000.0,
        "min_z": 4.0, "max_z": 60.0, "allow_k1": False,
        "exclude_mask_objs": [],
        "fit": {
            "C_NE_Tower_Outer_Top": (194.0, 158.0),
            "C_NW_Tower_Outer_Top": (1054.0, 160.0),
            "C_NE_Tower_Inner_Top": (312.0, 160.0),
            "C_NW_Tower_Inner_Top": (932.0, 160.0),
            "C_L4_Cornice_NE":      (189.0, 329.0),
            "C_L4_Cornice_NW":      (1056.0, 319.0),
            "C_G1_Fascia_NE":       (202.0, 508.0),
            "C_G1_Fascia_Mid":      (622.0, 502.0),
            "C_G1_Fascia_NW":       (1052.0, 492.0),
            "C_NW_tower_base":      (1061.0, 633.0),
            "B_Domelet_East_apex":  (1218.0, 368.0),
        },
        "unseen": {
            "C_Penthouse_NE_Roof":  (266.0, 102.0),
            "C_Penthouse_NW_Roof":  (984.0, 104.0),
            "C_L2_Canopy_NE":       (344.0, 456.0),
            "C_L2_Canopy_NW":       (912.0, 444.0),
        },
    },
    "cam_c_px1_006": {
        "image": "references/images/tour_px1/f_006.jpg",
        "f_init": 1150.0,
        "min_z": 4.0, "max_z": 60.0, "allow_k1": False,
        "exclude_mask_objs": [],
        "fit": {
            "C_NE_Tower_Outer_Top": (234.0, 158.0),
            "C_NW_Tower_Outer_Top": (892.0, 198.0),
            "C_NE_Tower_Inner_Top": (348.0, 166.0),
            "C_NW_Tower_Inner_Top": (790.0, 196.0),
            "C_L4_Cornice_NE":      (236.0, 338.0),
            "C_L4_Cornice_NW":      (890.0, 344.0),
            "C_NW_tower_base":      (894.0, 632.0),
            "B_Dome_apex":          (1245.0, 338.0),
            "B_Domelet_East_apex":  (950.0, 396.0),
            "B_EStair_E_cornice":   (1042.0, 412.0),
            "B_EStair_W_cornice":   (1105.0, 418.0),
        },
        "unseen": {
            "C_Penthouse_NE_Roof":  (306.0, 150.0),
            "C_Penthouse_NW_Roof":  (845.0, 150.0),
            "C_Lawn_Gazebo_SE_Apex":(425.0, 676.0),
            "C_Lawn_Gazebo_SW_Apex":(1048.0, 566.0),
        },
    },
    "cam_c_3am_004": {
        "image": "references/images/promo_3am/f_004.jpg",
        "f_init": 1200.0,
        "min_z": 4.0, "max_z": 80.0, "allow_k1": False,
        "exclude_mask_objs": ["Block_D_Computing"],
        "fit": {
            "C_NE_Tower_Outer_Top": (738.0, 272.0),
            "C_NW_Tower_Outer_Top": (1140.0, 272.0),
            "C_NE_Tower_Inner_Top": (796.0, 274.0),
            "C_NW_Tower_Inner_Top": (1080.0, 274.0),
            "C_L4_Cornice_NE":      (740.0, 378.0),
            "C_L4_Cornice_NW":      (1136.0, 376.0),
            "C_NW_tower_base":      (1134.0, 558.0),
            "C_Pergola_NE_top":     (768.0, 518.0),
            "C_Pergola_NW_top":     (1112.0, 502.0),
            "C_Lawn_Gazebo_SE_Apex":(845.0, 594.0),
            "C_Lawn_Gazebo_SW_Apex":(1225.0, 566.0),
        },
        "unseen": {
            "C_Penthouse_NE_Roof":  (768.0, 244.0),
            "C_Penthouse_NW_Roof":  (1108.0, 246.0),
            "C_G1_Fascia_Mid":      (940.0, 480.0),
        },
    },
    "cam_c_3am_019": {
        "image": "references/images/promo_3am/f_019.jpg",
        "f_init": 1200.0,
        "min_z": 1.6, "max_z": 8.0, "allow_k1": False,
        "exclude_mask_objs": [],
        "fit": {
            "C_SE_L4_cornice" if False else "C_SE_L4_Cornice": (390.0, 236.0),
            "C_L4_Cornice_NE":      (530.0, 212.0),
            "C_L4_Cornice_NW":      (822.0, 260.0),
            "C_NE_Tower_Outer_Top": (532.0, 82.0),
            "C_NW_Tower_Outer_Top": (818.0, 142.0),
            "C_SE_Corner_L7_Top":   (394.0, 102.0),
            "C_G1_Fascia_NE":       (535.0, 376.0),
            "B_Dome_apex":          (992.0, 294.0),
        },
        "unseen": {
            "C_Penthouse_NE_Roof":  (538.0, 60.0),
            "C_NE_Tower_Inner_Top": (582.0, 94.0),
            "C_G1_Fascia_NW":       (818.0, 386.0),
        },
    },
    "cam_c_l93_003": {
        "image": "references/images/drone_l93/frame_003.jpg",
        "f_init": 1000.0,
        "min_z": 1.6, "max_z": 18.0, "allow_k1": False,
        "exclude_mask_objs": [],
        "fit": {
            "C_NW_Tower_Outer_Top": (494.0, 142.0),
            "C_NE_Tower_Outer_Top": (208.0, 240.0),
            "C_L4_Cornice_NW":      (496.0, 294.0),
            "C_L4_Cornice_NE":      (222.0, 336.0),
            "C_SW_L4_Cornice":      (724.0, 344.0),
            "C_SW_Corner_L7_Top":   (722.0, 178.0),
            "C_Bridge_Roof_NE":     (730.0, 378.0),
            "C_Bridge_Roof_NW":     (760.0, 384.0),
            "B_EStair_W_cornice":   (908.0, 304.0),
            "B_EStair_E_cornice":   (812.0, 334.0),
        },
        "unseen": {
            "C_Penthouse_NW_Canopy":(492.0, 108.0),
            "C_NW_Tower_Inner_Top": (438.0, 160.0),
            "C_G1_Fascia_NW":       (496.0, 374.0),
        },
    },
    "cam_c_bq_004": {
        "image": "references/images/solar_bq/f_004.jpg",
        "f_init": 480.0,
        "min_z": 35.0, "max_z": 115.0, "allow_k1": True,
        "pos_hint": [-20.0, -145.0, 58.0],
        "exclude_mask_objs": [],
        "fit": {
            "C_Penthouse_SW_Outer": (162.0, 68.0),
            "C_Penthouse_SW_Inner": (236.0, 92.0),
            "C_SW_Corner_L7_Top":   (176.0, 132.0),
            "C_SW_L4_Cornice":      (206.0, 290.0),
            "C_South_Roof_Bay6":    (348.0, 174.0),
            "C_South_Roof_Bay12":   (526.0, 195.0),
            "C_Skylight_W_Apex":    (362.0, 108.0),
            "C_Skylight_E_Apex":    (502.0, 124.0),
            "B_Dome_apex":          (34.0, 118.0),
            "B_Domelet_SE_apex":    (145.0, 226.0),
        },
        "unseen": {
            "B_Domelet_East_apex":  (145.0, 226.0),
            "B_Domelet_North_apex": (138.0, 62.0),
        },
    },
    "cam_c_bq_001": {
        "image": "references/images/solar_bq/f_001.jpg",
        "f_init": 580.0,
        "min_z": 12.0, "max_z": 120.0, "allow_k1": True,
        "exclude_mask_objs": ["Block_D_Computing"],
        "fit": {
            "A_Dome_apex":          (470.0, 82.0),
            "A_SE_corner_roof":     (364.0, 126.0),
            "A_NE_corner_roof":     (568.0, 134.0),
            "B_Dome_apex":          (275.0, 74.0),
            "B_Domelet_North_apex": (358.0, 96.0),
            "C_NW_tower_base":      (214.0, 168.0),
            "C_NW_Tower_Outer_Top": (190.0, 72.0),
            "C_NE_Tower_Outer_Top": (88.0, 128.0),
            "C_Lawn_Gazebo_SW_Apex":(266.0, 180.0),
            "C_Lawn_Gazebo_SE_Apex":(171.0, 260.0),
        },
        "unseen": {
            "C_Lawn_Banyan_Center": (322.0, 188.0),
            "B_EStair_W_cornice":   (255.0, 108.0),
        },
    },
    "cam_c_wm8_002": {
        "image": "references/images/drone_wm8/frame_002.jpg",
        "f_init": 950.0,
        "min_z": 25.0, "max_z": 160.0, "allow_k1": True,
        "exclude_mask_objs": [],
        "fit": {
            "A_Dome_apex":          (944.0, 176.0),
            "A_NE_corner_roof":     (1164.0, 198.0),
            "A_SE_corner_roof":     (776.0, 212.0),
            "B_Dome_apex":          (744.0, 152.0),
            "B_EStair_W_cornice":   (660.0, 224.0),
            "C_NW_Tower_Outer_Top": (452.0, 94.0),
            "C_NE_Tower_Outer_Top": (174.0, 88.0),
            "C_NW_tower_base":      (440.0, 262.0),
            "C_Lawn_Gazebo_SE_Apex":(118.0, 282.0),
        },
        "unseen": {
            "C_Lawn_Banyan_Center": (372.0, 290.0),
            "C_L4_Cornice_NW":      (446.0, 156.0),
            "C_L4_Cornice_NE":      (178.0, 150.0),
        },
    },
    "cam_c_wk_023": {
        "image": "references/images/tour_wk/f_023.jpg",
        "f_init": 640.0,
        "min_z": 1.6, "max_z": 3.5, "allow_k1": True,
        "pos_hint": [-55.0, -78.0, 2.2],
        "exclude_mask_objs": ["Block_D_Computing"],
        "fit": {
            "C_NW_tower_base":      (696.0, 210.0),
            "C_G1_Fascia_NW":       (696.0, 14.0),
            "C_G1_Fascia_Mid":      (535.0, 58.0),
            "C_Plaza_NW_curb":      (236.0, 198.0),
            "C_Pergola_Mid_top":    (392.0, 88.0),
            "C_Pergola_NE_top":     (416.0, 116.0),
            "C_G1_Fascia_NE":       (468.0, 98.0),
        },
        "unseen": {
            "C_Lawn_Gazebo_SE_Apex":(254.0, 86.0),
            "C_Pergola_NW_top":     (318.0, 22.0),
        },
    },
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--landmarks", default=M_LMS)
    parser.add_argument("--out", default=OUT_JSON)
    args = parser.parse_args()

    with open(args.landmarks) as f:
        lms = json.load(f)["landmarks"]

    out = {}
    for cname, spec in DEV_CAMERAS.items():
        img_path = os.path.join(BASE_DIR, spec["image"])
        im = cv2.imread(img_path)
        if im is None:
            raise FileNotFoundError(img_path)
        h, w = im.shape[:2]
        cx, cy = w * 0.5, h * 0.5

        fit_keys = [k for k in spec["fit"] if k in lms]
        uns_keys = [k for k in spec["unseen"] if k in lms]
        pts3_fit = np.array([lms[k]["world_xyz"] for k in fit_keys], dtype=np.float64)
        pts2_fit = np.array([spec["fit"][k] for k in fit_keys], dtype=np.float64)

        rv, tv, Rm, cw, fl, k1_diag = solve_single_camera(
            pts3_fit, pts2_fit, w, h, spec["f_init"],
            min_z=spec["min_z"], max_z=spec["max_z"], allow_k1=spec["allow_k1"],
            pos_hint=spec.get("pos_hint"),
        )
        pr_fit = project_pts(pts3_fit, rv, tv, fl, cx, cy)
        errs_fit = np.sqrt(np.sum((pr_fit - pts2_fit) ** 2, axis=1))
        fit_rms = float(np.sqrt(np.mean(errs_fit ** 2)))
        fit_max = float(np.max(errs_fit))

        pts3_uns = np.array([lms[k]["world_xyz"] for k in uns_keys], dtype=np.float64)
        pts2_uns = np.array([spec["unseen"][k] for k in uns_keys], dtype=np.float64)
        pr_uns = project_pts(pts3_uns, rv, tv, fl, cx, cy)
        errs_uns = np.sqrt(np.sum((pr_uns - pts2_uns) ** 2, axis=1))
        uns_rms = float(np.sqrt(np.mean(errs_uns ** 2)))
        uns_max = float(np.max(errs_uns))

        lm_fit_rec = {
            k: {"obs_px": [round(float(pts2_fit[i, 0]), 2), round(float(pts2_fit[i, 1]), 2)],
                "proj_px": [round(float(pr_fit[i, 0]), 2), round(float(pr_fit[i, 1]), 2)],
                "err_px": round(float(errs_fit[i]), 2)}
            for i, k in enumerate(fit_keys)
        }
        lm_uns_rec = {
            k: {"obs_px": [round(float(pts2_uns[i, 0]), 2), round(float(pts2_uns[i, 1]), 2)],
                "proj_px": [round(float(pr_uns[i, 0]), 2), round(float(pr_uns[i, 1]), 2)],
                "err_px": round(float(errs_uns[i]), 2)}
            for i, k in enumerate(uns_keys)
        }

        out[cname] = {
            "image": spec["image"],
            "width": int(w),
            "height": int(h),
            "focal_px": round(float(fl), 2),
            "focal_35mm_equiv": round(float(fl * 36.0 / w), 2),
            "cx": cx,
            "cy": cy,
            "k1_diag": k1_diag,
            "rvec": [float(v) for v in rv],
            "tvec": [float(v) for v in tv],
            "R_world_to_cam": [[float(x) for x in row] for row in Rm],
            "cam_pos_world_xyz": [round(float(v), 3) for v in cw],
            "exclude_mask_objs": spec["exclude_mask_objs"],
            "reproj_rms_px": round(fit_rms, 2),
            "reproj_max_px": round(fit_max, 2),
            "unseen_eval_rms_px": round(uns_rms, 2),
            "unseen_eval_max_px": round(uns_max, 2),
            "landmarks": lm_fit_rec,
            "unseen_landmarks": lm_uns_rec,
        }
        print(
            f"{cname:15s}: pos={[round(float(v),1) for v in cw]} "
            f"f={fl:6.1f}px ({fl*36/w:4.1f}mm) "
            f"fit={fit_rms:5.1f}px ({100*fit_rms/w:4.2f}%W) "
            f"unseen={uns_rms:5.1f}px ({100*uns_rms/w:4.2f}%W)"
            + (f" k1={k1_diag:+.3f}" if k1_diag is not None else "")
        )

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print("Saved ->", args.out)


if __name__ == "__main__":
    main()
