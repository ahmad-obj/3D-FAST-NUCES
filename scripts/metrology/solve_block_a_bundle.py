#!/usr/bin/env python3
"""Phase 3.2 — Dedicated Multi-View Constrained Bundle Adjustment for Block A & FSM Courtyard.
Uses ONLY development references (keeps held-out set untouched: campus-5, drone_l93/f_019, walk_omh/f_008, tour_wk/f_023, drone_wm8/f_002)."""
import json
import math
import os
import sys
import cv2
import numpy as np
from scipy.optimize import least_squares

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from core.gis_loader import load_scene_data, uv_to_xy, terrain_z

OUT_DIR = os.path.join(BASE_DIR, "validation", "metrology")


def uvz(u, v, z):
    x, y = uv_to_xy(u, v)
    return np.array([x, y, z], dtype=np.float64)


def project_pts(pts3d, rvec, tvec, f, cx, cy):
    K = np.array([[f, 0.0, cx], [0.0, f, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    pr, _ = cv2.projectPoints(pts3d.reshape(-1, 1, 3), rvec, tvec, K, None)
    return pr.reshape(-1, 2)


def solve_init_pnp(pts3d, pts2d, w, h, f_init):
    cx, cy = w * 0.5, h * 0.5
    best = None
    for fl in (f_init * 0.7, f_init, f_init * 1.35):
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
                pr = project_pts(pts3d, rv, tv, fl, cx, cy)
                rms = float(np.sqrt(np.mean(np.sum((pr - pts2d) ** 2, axis=1))))
                if best is None or rms < best[0]:
                    best = (rms, rv.reshape(3), tv.reshape(3), fl)
            except Exception:
                continue
    return best[1], best[2], best[3]


def main():
    data = load_scene_data()
    tp = data["terrain_plane"]

    # Verified Block A horizontal envelope from OSM 979951495:
    # u_min = -152.22, u_max = -120.75 (su=31.47), v_min = -19.62, v_max = +55.78 (sv=75.40)
    # Exact OSM corners: SE=(-121.10, -19.94), NE=(-120.40, 55.91), NW=(-151.85, 55.65), SW=(-152.58, -19.30)
    z_terr_A = terrain_z(*uv_to_xy(-136.48, 18.08), tp)  # ~2.09 m
    z_court = terrain_z(*uv_to_xy(-98.0, 18.0), tp) + 0.55  # courtyard terrace ~2.25 m

    # Pin z_g0 = z_terr_A + 0.85 (2.94m) to anchor global Z datum; solve structural heights relative to z_g0!
    z_g0_fixed = z_terr_A + 0.85
    # Unknown parameters p:
    #  0: wing_h_l3bot (L3 soffit bottom above z_g0)
    #  1: wing_eave_h (Wing roof cornice top above z_g0)
    #  2: pav_eave_h (Center Pavilion roof cornice top above z_g0)
    #  3: pav_proj_u (how far Center Pav projects +u past wing wall u=-120.75)
    #  4: dome_u (dome center u)
    #  5: dome_r (dome drum/cupola radius m)
    #  6: dome_drum_h (dome drum height above roof_pav)
    #  7: dome_cap_h (dome apex height above drum_top)
    p0 = np.array([
        12.15,   # 0: wing_h_l3bot
        16.50,   # 1: wing_eave_h
        16.85,   # 2: pav_eave_h
        0.75,    # 3: pav_proj_u
        -128.5,  # 4: dome_u
        4.10,    # 5: dome_r
        2.40,    # 6: dome_drum_h
        2.75,    # 7: dome_cap_h
    ], dtype=np.float64)

    lo = np.array([11.8, 16.2, 16.5, 0.55, -129.2, 3.3, 1.8, 2.0])
    hi = np.array([12.6, 17.0, 17.3, 0.75, -127.5, 4.2, 2.8, 3.0])

    vc = 18.08
    cp_hw = 11.58  # half-width between outer tall column centers (23.15 / 2)
    pav_hw = 12.15 # half-width of Center Pavilion fascia (~24.3m)

    def eval_L(p):
        h_l3_bot, h_roof_w, h_roof_p, pav_du, d_u, d_r, d_dh, d_ch = p
        z_g0 = z_g0_fixed
        z_l3_bot = z_g0 + h_l3_bot
        z_roof_w = z_g0 + h_roof_w
        z_roof_p = z_g0 + h_roof_p
        z_drum_top = z_roof_p + d_dh
        z_apex = z_drum_top + d_ch
        u_wing = -120.75
        u_pav = u_wing + pav_du
        u_eave_p = u_pav + 0.85
        return {
            # East wing corners (actual OSM NE/SE; ground terrain slopes down from SE=1.91 to NE=1.38!)
            "A_SE_base":       uvz(-121.10, -19.94, terrain_z(*uv_to_xy(-121.10, -19.94), tp) + 0.15),
            "A_NE_base":       uvz(-120.40,  55.91, terrain_z(*uv_to_xy(-120.40,  55.91), tp) + 0.15),
            "A_SE_roof":       uvz(-121.10 + 0.80, -19.94 - 0.80, z_roof_w),
            "A_NE_roof":       uvz(-120.40 + 0.80,  55.91 + 0.80, z_roof_w),
            "A_NW_roof":       uvz(-151.85 - 0.80,  55.65 + 0.80, z_roof_w),
            "A_SW_roof":       uvz(-152.58 - 0.80, -19.30 - 0.80, z_roof_w),
            # Center Pavilion corners & columns
            "A_pav_roof_S":    uvz(u_eave_p, vc - pav_hw, z_roof_p),
            "A_pav_roof_N":    uvz(u_eave_p, vc + pav_hw, z_roof_p),
            "A_pav_soffit_S":  uvz(u_eave_p - 0.15, vc - pav_hw, z_l3_bot),
            "A_pav_soffit_N":  uvz(u_eave_p - 0.15, vc + pav_hw, z_l3_bot),
            "A_col_S_top":     uvz(u_pav + 0.35, vc - cp_hw, z_l3_bot),
            "A_col_N_top":     uvz(u_pav + 0.35, vc + cp_hw, z_l3_bot),
            "A_col_S_bot":     uvz(u_pav + 0.35, vc - cp_hw, z_g0),
            "A_col_N_bot":     uvz(u_pav + 0.35, vc + cp_hw, z_g0),
            # Portal (peach brick frame ~11.0m outer width, top ~ z_l3_bot - 0.55)
            "A_portal_top_S":  uvz(u_pav + 0.65, vc - 5.5, z_l3_bot - 0.55),
            "A_portal_top_N":  uvz(u_pav + 0.65, vc + 5.5, z_l3_bot - 0.55),
            "A_portal_top_mid":uvz(u_pav + 0.65, vc,       z_l3_bot - 0.55),
            # Dome (include N/S silhouette for East-viewing cams AND E/W silhouette for North-viewing px1!)
            "A_dome_apex":     uvz(d_u, vc, z_apex),
            "A_dome_drum_S":   uvz(d_u, vc - d_r, z_drum_top),
            "A_dome_drum_N":   uvz(d_u, vc + d_r, z_drum_top),
            "A_dome_drum_E":   uvz(d_u + d_r, vc, z_drum_top),
            "A_dome_drum_W":   uvz(d_u - d_r, vc, z_drum_top),
            "A_dome_base_S":   uvz(d_u, vc - d_r, z_roof_p),
            "A_dome_base_N":   uvz(d_u, vc + d_r, z_roof_p),
            # North facade portal
            "A_N_portal_top_W":uvz(-136.48 - 4.8, 55.9 + 0.6, z_l3_bot - 0.55),
            "A_N_portal_top_E":uvz(-136.48 + 4.8, 55.9 + 0.6, z_l3_bot - 0.55),
            "A_N_portal_bot_W":uvz(-136.48 - 4.8, 55.9 + 0.6, terrain_z(*uv_to_xy(-136.48, 55.9), tp) + 0.15),
            # Courtyard ground anchors (from rectified tour_0w/f_022!)
            "C_landing_SE":    uvz(-114.4, 11.4, z_g0 - 0.60),
            "C_landing_NE":    uvz(-114.4, 24.8, z_g0 - 0.60),
            "C_steps_ave_S":   uvz(-83.1, 16.0, z_g0 - 1.05),
            "C_steps_ave_N":   uvz(-83.1, 20.2, z_g0 - 1.05),
            "C_fount_W_S":     uvz(-100.2, 18.08 - 2.1, z_g0 - 0.20),
            "C_fount_W_N":     uvz(-100.2, 18.08 + 2.1, z_g0 - 0.20),
        }

    cams = [
        {
            "name": "cam_a_f003",
            "image": "references/images/promo_3am/f_003.jpg",
            "f_init": 1800.0,
            "obs": {
                "A_SE_base": (182.0, 578.0),
                "A_NE_base": (1004.0, 578.0),
                "A_SE_roof": (169.0, 389.0),
                "A_NE_roof": (1010.0, 381.0),
                "A_pav_roof_S": (456.0, 382.0),
                "A_pav_roof_N": (728.0, 382.0),
                "A_pav_soffit_S": (456.0, 434.0),
                "A_pav_soffit_N": (726.0, 434.0),
                "A_portal_top_mid": (590.0, 452.0),
                "A_dome_apex": (594.0, 304.0),
                "A_dome_drum_S": (549.0, 338.0),
                "A_dome_drum_N": (638.0, 338.0),
            },
        },
        {
            "name": "cam_a_fsm4k",
            "image": "references/images/official/fsm-photo-3.webp",
            "f_init": 3840.0,
            "obs": {
                "A_pav_roof_S": (1000.0, 517.0),
                "A_pav_roof_N": (2925.0, 515.0),
                "A_pav_soffit_S": (1005.0, 881.0),
                "A_pav_soffit_N": (2920.0, 881.0),
                "A_col_S_top": (1071.0, 881.0),
                "A_col_N_top": (2871.0, 881.0),
                "A_col_S_bot": (1062.0, 1833.0),
                "A_col_N_bot": (2871.0, 1833.0),
                "A_portal_top_S": (1545.0, 926.0),
                "A_portal_top_N": (2385.0, 926.0),
                "A_dome_apex": (1965.0, 240.0),
                "A_dome_drum_S": (1760.0, 355.0),
                "A_dome_drum_N": (2160.0, 355.0),
                "C_fount_W_S": (1490.0, 2075.0),
                "C_fount_W_N": (2450.0, 2075.0),
            },
        },
        {
            "name": "cam_a_campus100",
            "image": "references/images/official/campus-100.webp",
            "f_init": 1800.0,
            "obs": {
                "A_SE_base": (320.0, 855.0),
                "A_SE_roof": (368.0, 583.0),
                "A_NE_roof": (1314.0, 491.0),
                "A_pav_roof_S": (762.0, 540.0),
                "A_pav_roof_N": (1065.0, 515.0),
                "A_col_S_top": (755.0, 634.0),
                "A_col_N_top": (1055.0, 608.0),
                "A_col_S_bot": (756.0, 800.0),
                "A_dome_apex": (860.0, 412.0),
                "A_dome_drum_S": (812.0, 453.0),
                "A_dome_drum_N": (918.0, 448.0),
            },
        },
        {
            "name": "cam_a_px1",
            "image": "references/images/tour_px1/f_001.jpg",
            "f_init": 800.0,
            "obs": {
                "A_NE_base": (972.0, 476.0),
                "A_NE_roof": (964.0, 198.0),
                "A_SE_roof": (760.0, 224.0),
                "A_pav_roof_N": (832.0, 215.0),
                "A_pav_roof_S": (792.0, 220.0),
                "A_dome_apex": (895.0, 134.0),
                "A_dome_drum_E": (855.0, 174.0),
                "A_dome_drum_W": (932.0, 174.0),
                "A_N_portal_top_E": (1088.0, 286.0),
                "A_N_portal_top_W": (1210.0, 282.0),
                "A_N_portal_bot_W": (1200.0, 466.0),
                "C_landing_SE": (806.0, 352.0),
            },
        },
        {
            "name": "cam_a_f022_ground",
            "image": "references/images/promo_3am/f_022.jpg",
            "f_init": 1200.0,
            "obs": {
                "A_pav_roof_S": (391.0, 138.0),
                "A_pav_roof_N": (855.0, 146.0),
                "A_pav_soffit_S": (395.0, 224.0),
                "A_pav_soffit_N": (852.0, 232.0),
                "A_col_N_top": (838.0, 240.0),
                "A_col_N_bot": (830.0, 444.0),
                "A_portal_top_S": (522.0, 233.0),
                "A_portal_top_N": (736.0, 234.0),
                "A_dome_apex": (616.0, 84.0),
                "A_dome_drum_S": (556.0, 118.0),
                "A_dome_drum_N": (676.0, 118.0),
                "C_steps_ave_S": (434.0, 608.0),
                "C_steps_ave_N": (818.0, 608.0),
            },
        },
    ]

    L0 = eval_L(p0)
    cam_inits = []
    cam_dims = []
    for c in cams:
        im = cv2.imread(os.path.join(BASE_DIR, c["image"]))
        h, w = im.shape[:2]
        names = list(c["obs"].keys())
        pts3d = np.array([L0[k] for k in names], dtype=np.float64)
        pts2d = np.array([c["obs"][k] for k in names], dtype=np.float64)
        rv, tv, fl = solve_init_pnp(pts3d, pts2d, w, h, c["f_init"])
        R, _ = cv2.Rodrigues(rv)
        Cw = -(R.T @ tv)
        pr0 = project_pts(pts3d, rv, tv, fl, w * 0.5, h * 0.5)
        rms0 = float(np.sqrt(np.mean(np.sum((pr0 - pts2d) ** 2, axis=1))))
        print(f"[Init] {c['name']:18s}: f={fl*36/w:5.1f}mm  C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.1f})  rms={rms0:5.1f}px")
        cam_inits.append((rv, tv, fl))
        cam_dims.append((w, h, names, pts2d))

    n_p = len(p0)
    n_c = len(cams)
    x0 = np.concatenate([p0] + [np.concatenate([rv, tv, [math.log(fl)]]) for rv, tv, fl in cam_inits])
    x_lo = np.concatenate([lo] + [np.concatenate([rv - 1.0, tv - 80.0, [math.log(0.55 * w)]]) for (rv, tv, fl), (w, _, _, _) in zip(cam_inits, cam_dims)])
    x_hi = np.concatenate([hi] + [np.concatenate([rv + 1.0, tv + 80.0, [math.log(1.90 * w)]]) for (rv, tv, fl), (w, _, _, _) in zip(cam_inits, cam_dims)])

    def res(x):
        p = x[:n_p]
        L = eval_L(p)
        out = []
        idx = n_p
        for ci in range(n_c):
            rv, tv, fl = x[idx:idx+3], x[idx+3:idx+6], math.exp(x[idx+6])
            idx += 7
            w, h, names, pts2d = cam_dims[ci]
            pts3d = np.array([L[k] for k in names], dtype=np.float64)
            pr = project_pts(pts3d, rv, tv, fl, w * 0.5, h * 0.5)
            out.append(((pr - pts2d) * (1280.0 / w)).ravel())
        return np.concatenate(out)

    sol = least_squares(res, x0, bounds=(x_lo, x_hi), loss="soft_l1", f_scale=4.0, max_nfev=400)
    p_opt = sol.x[:n_p]
    J = sol.jac
    s2 = float(np.sum(sol.fun ** 2) / max(1, len(sol.fun) - len(sol.x)))
    cov = np.linalg.pinv(J.T @ J) * s2
    se = np.sqrt(np.maximum(0.0, np.diag(cov)))[:n_p]

    names_p = ["wing_h_l3bot", "wing_eave_h", "pav_eave_h", "pav_proj_u", "dome_u", "dome_r", "dome_drum_h", "dome_cap_h"]
    print(f"\n=== Solved Block A Geometry (z_g0 pinned = {z_g0_fixed:.3f} m) ===")
    for i, nm in enumerate(names_p):
        print(f"  {nm:16s}: {p_opt[i]:8.3f} +/- {se[i]:5.3f}")
    print(f"  -> Dome apex above z_g0    = {p_opt[2] + p_opt[6] + p_opt[7]:.2f} m (abs Z = {z_g0_fixed + p_opt[2] + p_opt[6] + p_opt[7]:.2f} m)")

    idx = n_p
    L_opt = eval_L(p_opt)
    print("\n=== Solved Camera Poses & Residuals ===")
    for ci, c in enumerate(cams):
        rv, tv, fl = sol.x[idx:idx+3], sol.x[idx+3:idx+6], float(math.exp(sol.x[idx+6]))
        idx += 7
        w, h, names, pts2d = cam_dims[ci]
        pts3d = np.array([L_opt[k] for k in names], dtype=np.float64)
        pr = project_pts(pts3d, rv, tv, fl, w * 0.5, h * 0.5)
        errs = np.linalg.norm(pr - pts2d, axis=1)
        R, _ = cv2.Rodrigues(rv)
        Cw = -(R.T @ tv)
        print(f"  {c['name']:18s}: f={fl*36/w:5.1f}mm  C=({Cw[0]:6.1f},{Cw[1]:6.1f},{Cw[2]:5.2f})  RMS={np.sqrt(np.mean(errs**2)):5.2f}px  max={errs.max():5.2f}px")
        for li, lk in enumerate(names):
            if errs[li] > 8.0:
                print(f"     {lk:18s} obs={pts2d[li].tolist()} proj={[round(float(pr[li,0]),1), round(float(pr[li,1]),1)]} err={errs[li]:.1f}")


if __name__ == "__main__":
    main()
