#!/usr/bin/env python3
"""Phase 5.2 — Multi-View Constrained Bundle Adjustment for Block C (Computing) & CS Lawn.

Anchors Block C strictly to Block A (Phase 3) and Block B (Phase 4) verified 3D landmarks
and OSM footprint 1213959846 (u in [-72.17, -9.47], v in [-82.73, -54.96]) across 6 views:
  1. promo_3am/f_004.jpg      (Block C + D + Pergola + Block B edge + Gazebos)
  2. drone_wm8/frame_020.jpg  (Frontal Block C North + Block B East wing)
  3. tour_px1/f_006.jpg       (Oblique NE Block C + Block B full courtyard)
  4. drone_l93/frame_003.jpg  (Oblique West -u + B-C bridge + Block B East stair)
  5. promo_3am/f_019.jpg      (Oblique East +u + North +v + Block B dome)
  6. solar_bq/f_001.jpg       (High elevated NW->SE overview: Block A + B + C + CS Lawn + Banyan + Gazebos)
"""
import json
import math
import os
import sys
import cv2
import numpy as np
from scipy.optimize import least_squares

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from core.gis_loader import load_scene_data, uv_to_xy, xy_to_uv, terrain_z

OUT_DIR = os.path.join(BASE_DIR, "validation", "metrology")
os.makedirs(OUT_DIR, exist_ok=True)


def uvz(u, v, z):
    x, y = uv_to_xy(u, v)
    return np.array([x, y, z], dtype=np.float64)


def project_pts(pts3d, rvec, tvec, f, cx, cy, k1=0.0):
    K = np.array([[f, 0.0, cx], [0.0, f, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    dist = np.array([k1, 0.0, 0.0, 0.0], dtype=np.float64) if abs(k1) > 1e-9 else None
    pr, _ = cv2.projectPoints(pts3d.reshape(-1, 1, 3), rvec, tvec, K, dist)
    return pr.reshape(-1, 2)


def solve_init_pnp(pts3d, pts2d, w, h, f_init):
    cx, cy = w * 0.5, h * 0.5
    best = None
    for fl in (f_init * 0.6, f_init * 0.85, f_init, f_init * 1.25, f_init * 1.6):
        K = np.array([[fl, 0.0, cx], [0.0, fl, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        for flag in (cv2.SOLVEPNP_EPNP, cv2.SOLVEPNP_SQPNP, cv2.SOLVEPNP_ITERATIVE):
            try:
                ok, rv, tv = cv2.solvePnP(pts3d, pts2d, K, None, flags=flag)
                if not ok:
                    continue
                R, _ = cv2.Rodrigues(rv)
                pc = (R @ pts3d.T + tv.reshape(3, 1)).T
                cw = -(R.T @ tv.reshape(3))
                if np.any(pc[:, 2] <= 1.0) or cw[2] < 1.0:
                    continue
                pr = project_pts(pts3d, rv, tv, fl, cx, cy)
                rms = float(np.sqrt(np.mean(np.sum((pr - pts2d) ** 2, axis=1))))
                if best is None or rms < best[0]:
                    best = (rms, rv.reshape(3), tv.reshape(3), float(fl))
            except Exception:
                continue
    return best[1], best[2], best[3]


def main():
    data = load_scene_data()
    tp = data["terrain_plane"]
    with open(os.path.join(BASE_DIR, "validation/mesh_landmarks_phase4.json")) as f:
        p4_lms = json.load(f)["landmarks"]

    # Verified Block C GIS footprint (OSM 1213959846)
    u_min, u_max = -72.17, -9.47
    uc = 0.5 * (u_min + u_max)  # -40.82
    v_min, v_max = -82.73, -54.96

    # Initial parameter vector p (20 parameters):
    # [z_plaza, h_gl1, h_l2, h_l3, h_l4, h_l57, h_pent, tower_w,
    #  d_l34_setback, d_l57_setback, perg_v_front, perg_h,
    #  banyan_u, banyan_v, gaz_sw_u, gaz_sw_v, gaz_se_u, gaz_se_v, gaz_e_u, gaz_e_v]
    p0 = np.array([
        1.22,    # 0: z_plaza
        7.85,    # 1: h_gl1 (plaza to top of L1/L2 slab)
        3.60,    # 2: h_l2
        3.80,    # 3: h_l3
        4.00,    # 4: h_l4 (to top of bold L4 cornice)
        13.50,   # 5: h_l57 (3 floors L5, L6, L7 to L7 roof parapet top)
        2.90,    # 6: h_pent (L8 penthouse above L7 roof parapet)
        9.20,    # 7: tower_w (corner tower front width along u)
        1.50,    # 8: d_l34_setback behind v_max
        2.60,    # 9: d_l57_setback (central recessed span behind v_max)
        -46.5,   # 10: perg_v_front (front post line v)
        5.10,    # 11: perg_h above z_plaza
        -62.0,   # 12: banyan_u
        -24.0,   # 13: banyan_v
        -66.0,   # 14: gaz_sw_u
        -40.5,   # 15: gaz_sw_v
        -15.0,   # 16: gaz_se_u
        -40.5,   # 17: gaz_se_v
        -6.0,    # 18: gaz_e_u
        -44.5,   # 19: gaz_e_v
    ], dtype=np.float64)

    lo = np.array([1.18, 7.2, 3.4, 3.5, 3.8, 12.0, 2.4, 8.6, 0.8, 1.8, -48.5, 4.2, -68.0, -32.0, -72.0, -44.5, -22.0, -44.5, -10.0, -48.0])
    hi = np.array([1.26, 8.6, 4.2, 4.3, 4.7, 14.8, 3.6, 9.8, 2.2, 3.6, -44.5, 5.6, -54.0, -14.0, -58.0, -37.0, -10.0, -37.0, -2.0, -38.0])

    def eval_L(p):
        (z_pl, h_gl1, h_l2, h_l3, h_l4, h_l57, h_pent, tw,
         d34, d57, pv_f, perg_h, ban_u, ban_v, gsw_u, gsw_v, gse_u, gse_v, ge_u, ge_v) = p
        z_g2 = z_pl + h_gl1
        z_l2 = z_g2 + h_l2
        z_l3 = z_l2 + h_l3
        z_l4 = z_l3 + h_l4
        z_l7 = z_l4 + h_l57
        z_pent = z_l7 + h_pent

        v_l34 = v_max - d34
        v_l57 = v_max - d57

        # Ground z estimates for CS Lawn features
        z_ban = terrain_z(*uv_to_xy(ban_u, ban_v), tp) + 0.15
        z_gsw = terrain_z(*uv_to_xy(gsw_u, gsw_v), tp) + 0.25
        z_gse = terrain_z(*uv_to_xy(gse_u, gse_v), tp) + 0.25
        z_ge  = terrain_z(*uv_to_xy(ge_u, ge_v), tp) + 0.25

        return {
            # Frozen Phase 3 & 4 anchors
            "A_Dome_apex":            np.array(p4_lms["A_Dome_apex"]["world_xyz"]),
            "A_SE_corner_roof":       np.array(p4_lms["A_SE_corner_roof"]["world_xyz"]),
            "A_NE_corner_roof":       np.array(p4_lms["A_NE_corner_roof"]["world_xyz"]),
            "A_East_Landing_NE":      np.array(p4_lms["A_East_Landing_NE"]["world_xyz"]),
            "B_Dome_apex":            np.array(p4_lms["B_Dome_apex"]["world_xyz"]),
            "B_Domelet_North_apex":   np.array(p4_lms["B_Domelet_North_apex"]["world_xyz"]),
            "B_Domelet_East_apex":    np.array(p4_lms["B_Domelet_East_apex"]["world_xyz"]),
            "B_Domelet_SE_apex":      np.array(p4_lms["B_Domelet_SE_apex"]["world_xyz"]),
            "B_Corner_NE_East_roof":  np.array(p4_lms["B_Corner_NE_East_roof"]["world_xyz"]),
            "B_Corner_NE_East_base":  np.array(p4_lms["B_Corner_NE_East_base"]["world_xyz"]),
            "B_Corner_SE_roof":       np.array(p4_lms["B_Corner_SE_roof"]["world_xyz"]),
            "B_EStair_W_cornice":     np.array(p4_lms["B_EStair_W_cornice"]["world_xyz"]),
            "B_EStair_E_cornice":     np.array(p4_lms["B_EStair_E_cornice"]["world_xyz"]),
            "B_NStair_S_cornice":     np.array(p4_lms["B_NStair_S_cornice"]["world_xyz"]),
            "B_NStair_N_cornice":     np.array(p4_lms["B_NStair_N_cornice"]["world_xyz"]),
            "B_Ch_Portal_N_cornice":  np.array(p4_lms["B_Ch_Portal_N_cornice"]["world_xyz"]),
            "B_Fount_apex":           np.array(p4_lms["B_Fount_apex"]["world_xyz"]),
            "B_Planter_E":            np.array(p4_lms["B_Planter_E"]["world_xyz"]),
            # Block C solved landmarks
            "C_NW_base":              uvz(u_min, v_max, z_pl),
            "C_NE_base":              uvz(u_max, v_max, z_pl),
            "C_SE_base":              uvz(u_max, v_min, z_pl),
            "C_NW_L2_eave":           uvz(u_min, v_max, z_l2),
            "C_NE_L2_eave":           uvz(u_max, v_max, z_l2),
            "C_NW_L4_cornice":        uvz(u_min, v_max - 0.1, z_l4),
            "C_NE_L4_cornice":        uvz(u_max, v_max - 0.1, z_l4),
            "C_SE_L4_cornice":        uvz(u_max, v_min, z_l4),
            "C_SW_L4_cornice":        uvz(u_min, v_min, z_l4),
            "C_NW_L7_parapet":        uvz(u_min, v_max - 0.1, z_l7),
            "C_NE_L7_parapet":        uvz(u_max, v_max - 0.1, z_l7),
            "C_NW_pent_top":          uvz(u_min + 4.8, v_max - 0.1, z_pent),
            "C_NE_pent_top":          uvz(u_max - 4.8, v_max - 0.1, z_pent),
            "C_SW_pent_top":          uvz(u_min + 4.8, v_min + 2.0, z_pent),
            "C_SE_pent_top":          uvz(u_max - 4.8, v_min + 2.0, z_pent),
            "C_Tower_W_in_L7":        uvz(u_min + tw, v_max - 0.1, z_l7),
            "C_Tower_E_in_L7":        uvz(u_max - tw, v_max - 0.1, z_l7),
            "C_Center_L7_top":        uvz(uc, v_l57, z_l7),
            "C_Center_L4_cornice":    uvz(uc, v_l34 + 0.5, z_l4),
            "C_Center_L2_top":        uvz(uc, v_max - 0.2, z_l2),
            "C_Center_L1_top":        uvz(uc, v_max, z_g2),
            "C_Perg_W_top":           uvz(u_min + 7.5, pv_f, z_pl + perg_h),
            "C_Perg_E_top":           uvz(u_max - 7.5, pv_f, z_pl + perg_h),
            "C_Banyan_center_bot":    uvz(ban_u, ban_v, z_ban + 5.0),
            "C_Gaz_SW_apex":          uvz(gsw_u, gsw_v, z_gsw + 3.85),
            "C_Gaz_SE_apex":          uvz(gse_u, gse_v, z_gse + 3.85),
            "C_Gaz_East_apex":        uvz(ge_u, ge_v, z_ge + 3.85),
        }

    # Pixel observations verified from grid_c_*.png
    cams_obs = {
        "wm8_020": {
            "path": "references/images/drone_wm8/frame_020.jpg",
            "f_init": 1000.0,
            "obs": {
                "C_NE_base":             (201.0, 667.0),
                "C_NW_base":             (1061.0, 633.0),
                "C_NE_L4_cornice":       (189.0, 329.0),
                "C_NW_L4_cornice":       (1056.0, 319.0),
                "C_NE_L7_parapet":       (194.0, 158.0),
                "C_NW_L7_parapet":       (1054.0, 160.0),
                "C_NE_pent_top":         (266.0, 102.0),
                "C_NW_pent_top":         (984.0, 104.0),
                "C_Tower_E_in_L7":       (312.0, 160.0),
                "C_Tower_W_in_L7":       (932.0, 160.0),
                "C_Center_L7_top":       (622.0, 160.0),
                "C_Center_L4_cornice":   (622.0, 326.0),
                "C_Center_L2_top":       (622.0, 434.0),
                "C_Center_L1_top":       (622.0, 502.0),
                "B_Domelet_East_apex":   (1218.0, 368.0),
            },
        },
        "px1_006": {
            "path": "references/images/tour_px1/f_006.jpg",
            "f_init": 1150.0,
            "obs": {
                "C_NE_base":             (308.0, 692.0),
                "C_NW_base":             (894.0, 632.0),
                "C_NE_L4_cornice":       (236.0, 338.0),
                "C_NW_L4_cornice":       (890.0, 344.0),
                "C_NE_L7_parapet":       (234.0, 158.0),
                "C_NW_L7_parapet":       (892.0, 198.0),
                "C_NE_pent_top":         (306.0, 150.0),
                "C_NW_pent_top":         (845.0, 150.0),
                "C_Tower_E_in_L7":       (348.0, 166.0),
                "C_Tower_W_in_L7":       (790.0, 196.0),
                "B_Dome_apex":           (1245.0, 338.0),
                "B_Domelet_East_apex":   (950.0, 396.0),
                "B_EStair_E_cornice":    (1042.0, 412.0),
                "B_EStair_W_cornice":    (1105.0, 418.0),
                "C_Gaz_SE_apex":         (425.0, 676.0),
                "C_Gaz_SW_apex":         (1048.0, 566.0),
            },
        },
        "3am_004": {
            "path": "references/images/promo_3am/f_004.jpg",
            "f_init": 1200.0,
            "obs": {
                "C_NE_base":             (754.0, 566.0),
                "C_NW_base":             (1134.0, 558.0),
                "C_NE_L4_cornice":       (740.0, 378.0),
                "C_NW_L4_cornice":       (1136.0, 376.0),
                "C_NE_L7_parapet":       (738.0, 272.0),
                "C_NW_L7_parapet":       (1140.0, 272.0),
                "C_NE_pent_top":         (768.0, 244.0),
                "C_NW_pent_top":         (1108.0, 246.0),
                "C_Tower_E_in_L7":       (796.0, 274.0),
                "C_Tower_W_in_L7":       (1080.0, 274.0),
                "C_Perg_E_top":          (786.0, 518.0),
                "C_Perg_W_top":          (1102.0, 502.0),
                "C_Gaz_SE_apex":         (845.0, 594.0),
                "C_Gaz_SW_apex":         (1225.0, 566.0),
            },
        },
        "3am_019": {
            "path": "references/images/promo_3am/f_019.jpg",
            "f_init": 1200.0,
            "min_z": 1.8, "max_z": 5.5,
            "obs": {
                "C_SE_L4_cornice":       (390.0, 236.0),
                "C_NE_L4_cornice":       (530.0, 212.0),
                "C_SE_pent_top":         (402.0, 74.0),
                "C_NE_pent_top":         (538.0, 60.0),
                "C_NE_L7_parapet":       (532.0, 82.0),
                "C_NW_L7_parapet":       (818.0, 142.0),
                "C_NW_L4_cornice":       (822.0, 260.0),
                "C_NE_L2_eave":          (535.0, 326.0),
                "B_Dome_apex":           (992.0, 294.0),
            },
        },
        "bq_001": {
            "path": "references/images/solar_bq/f_001.jpg",
            "f_init": 620.0,
            "obs": {
                "A_Dome_apex":           (470.0, 82.0),
                "A_SE_corner_roof":      (364.0, 126.0),
                "A_NE_corner_roof":      (568.0, 134.0),
                "B_Dome_apex":           (275.0, 74.0),
                "B_Domelet_North_apex":  (358.0, 96.0),
                "C_NW_base":             (214.0, 168.0),
                "C_NE_base":             (92.0, 258.0),
                "C_NW_L7_parapet":       (190.0, 72.0),
                "C_NE_L7_parapet":       (88.0, 128.0),
                "C_SE_pent_top":         (12.0, 118.0),
                "C_Banyan_center_bot":   (322.0, 175.0),
                "C_Gaz_SW_apex":         (266.0, 180.0),
                "C_Gaz_SE_apex":         (171.0, 260.0),
            },
        },
        "wm8_002": {
            "path": "references/images/drone_wm8/frame_002.jpg",
            "f_init": 950.0,
            "obs": {
                "A_Dome_apex":           (944.0, 176.0),
                "A_NE_corner_roof":      (1164.0, 198.0),
                "A_SE_corner_roof":      (776.0, 212.0),
                "B_Dome_apex":           (744.0, 152.0),
                "B_EStair_W_cornice":    (660.0, 224.0),
                "C_NW_L7_parapet":       (452.0, 94.0),
                "C_NE_L7_parapet":       (174.0, 88.0),
                "C_NW_base":             (440.0, 262.0),
                "C_NE_base":             (184.0, 272.0),
                "C_Banyan_center_bot":   (372.0, 280.0),
                "C_Gaz_SE_apex":         (118.0, 282.0),
            },
        },
    }

    L0 = eval_L(p0)
    cam_order = list(cams_obs.keys())
    cam_inits, cam_meta = [], {}
    for cname in cam_order:
        sp = cams_obs[cname]
        im = cv2.imread(os.path.join(BASE_DIR, sp["path"]))
        h, w = im.shape[:2]
        cam_meta[cname] = {"w": w, "h": h, "cx": w * 0.5, "cy": h * 0.5, "keys": list(sp["obs"].keys())}
        pts3 = np.array([L0[k] for k in cam_meta[cname]["keys"]], dtype=np.float64)
        pts2 = np.array([sp["obs"][k] for k in cam_meta[cname]["keys"]], dtype=np.float64)
        rv, tv, fl = solve_init_pnp(pts3, pts2, w, h, sp["f_init"])
        cam_inits.append((rv, tv, fl))
        print(f"Init {cname:10s}: f={fl:6.1f}px ({fl*36/w:4.1f}mm eq)")

    x0 = list(p0)
    x_lo = list(lo)
    x_hi = list(hi)
    for idx_c, (rv, tv, fl) in enumerate(cam_inits):
        cname = cam_order[idx_c]
        sp = cams_obs[cname]
        z_lo = sp.get("min_z", 2.0)
        z_hi = sp.get("max_z", 220.0)
        R0, _ = cv2.Rodrigues(rv)
        cw0 = -(R0.T @ tv)
        cw0[2] = max(z_lo + 0.1, min(z_hi - 0.1, float(cw0[2])))
        x0.extend(rv.tolist() + cw0.tolist() + [math.log(fl), 0.0])
        k1_bound = 0.01 if cname in ("wm8_020", "3am_004", "3am_019", "px1_006") else 0.16
        x_lo.extend((rv - 0.8).tolist() + (cw0 - 90.0).tolist() + [math.log(fl * 0.55), -k1_bound])
        x_hi.extend((rv + 0.8).tolist() + (cw0 + 90.0).tolist() + [math.log(fl * 1.75), k1_bound])
        x_lo[-3] = z_lo
        x_hi[-3] = z_hi

    x0 = np.array(x0, dtype=np.float64)
    x_lo = np.array(x_lo, dtype=np.float64)
    x_hi = np.array(x_hi, dtype=np.float64)
    n_p = len(p0)

    def residuals(x):
        L = eval_L(x[:n_p])
        res = []
        off = n_p
        for cname in cam_order:
            m = cam_meta[cname]
            rv = x[off:off+3]
            Cw = x[off+3:off+6]
            fl = math.exp(x[off+6])
            k1 = x[off+7]
            off += 8
            Rm, _ = cv2.Rodrigues(rv)
            tv = -(Rm @ Cw)
            pts3 = np.array([L[k] for k in m["keys"]], dtype=np.float64)
            pts2 = np.array([cams_obs[cname]["obs"][k] for k in m["keys"]], dtype=np.float64)
            pr = project_pts(pts3, rv, tv, fl, m["cx"], m["cy"], k1=k1)
            scale = 1280.0 / float(m["w"])
            res.append(((pr - pts2) * scale).ravel())
        return np.concatenate(res)

    sol = least_squares(residuals, x0, bounds=(x_lo, x_hi), loss="soft_l1", f_scale=4.0, max_nfev=800)
    p_opt = sol.x[:n_p]
    L_opt = eval_L(p_opt)

    print("\n=== Solved Block C & CS Lawn Bundle Parameters ===")
    names = [
        "z_plaza_m", "h_gl1_m", "h_l2_m", "h_l3_m", "h_l4_m", "h_l57_m", "h_pent_m", "tower_w_m",
        "d_l34_setback_m", "d_l57_setback_m", "perg_v_front_m", "perg_h_m",
        "banyan_u", "banyan_v", "gaz_sw_u", "gaz_sw_v", "gaz_se_u", "gaz_se_v", "gaz_e_u", "gaz_e_v",
    ]
    solved_dict = {}
    for nm, val in zip(names, p_opt):
        solved_dict[nm] = round(float(val), 3)
        print(f"  {nm:20s} = {val:8.3f}")

    z_pl = p_opt[0]
    heights_above_plaza = {
        "g_l1_top": round(float(p_opt[1]), 3),
        "l2_top": round(float(p_opt[1] + p_opt[2]), 3),
        "l3_top": round(float(p_opt[1] + p_opt[2] + p_opt[3]), 3),
        "l4_cornice_top": round(float(p_opt[1] + p_opt[2] + p_opt[3] + p_opt[4]), 3),
        "l7_roof_top": round(float(p_opt[1] + p_opt[2] + p_opt[3] + p_opt[4] + p_opt[5]), 3),
        "penthouse_top": round(float(p_opt[1] + p_opt[2] + p_opt[3] + p_opt[4] + p_opt[5] + p_opt[6]), 3),
    }
    print("\nHeights above plaza (z_plaza = {:.3f}m):".format(z_pl), heights_above_plaza)

    cam_results = {}
    off = n_p
    for cname in cam_order:
        m = cam_meta[cname]
        rv = sol.x[off:off+3]
        Cw = sol.x[off+3:off+6]
        fl = math.exp(sol.x[off+6])
        k1 = sol.x[off+7]
        off += 8
        Rm, _ = cv2.Rodrigues(rv)
        tv = -(Rm @ Cw)
        pts3 = np.array([L_opt[k] for k in m["keys"]], dtype=np.float64)
        pts2 = np.array([cams_obs[cname]["obs"][k] for k in m["keys"]], dtype=np.float64)
        pr = project_pts(pts3, rv, tv, fl, m["cx"], m["cy"], k1=k1)
        errs = np.linalg.norm(pr - pts2, axis=1)
        rms = float(np.sqrt(np.mean(errs ** 2)))
        cam_results[cname] = {
            "focal_35mm": round(fl * 36.0 / m["w"], 2),
            "k1": round(float(k1), 4),
            "cam_pos_xyz": [round(float(v), 2) for v in Cw],
            "rms_px": round(rms, 2),
            "pct_w": round(100.0 * rms / m["w"], 2),
        }
        print(f"  {cname:10s}: f={fl*36/m['w']:5.1f}mm k1={k1:+.3f} C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.1f}) RMS={rms:5.2f}px ({100*rms/m['w']:4.2f}%W)")
        worst = sorted(zip(m["keys"], errs.tolist()), key=lambda t: -t[1])[:3]
        print("    worst:", [(k, round(e, 1)) for k, e in worst])

    out_path = os.path.join(OUT_DIR, "block_c_bundle_solution.json")
    with open(out_path, "w") as f:
        json.dump({
            "solved_parameters": solved_dict,
            "heights_above_plaza_m": heights_above_plaza,
            "cameras": cam_results,
        }, f, indent=2)
    print("Saved ->", out_path)


if __name__ == "__main__":
    main()
