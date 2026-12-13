#!/usr/bin/env python3
"""Phase 4.2 — Multi-View Constrained Bundle Adjustment for Block B (FSE) & Front Garden.

Anchors Block B strictly to Block A's verified Phase 3 frame via `campus-100.webp`
and jointly fits Block B across 4K `fse-photo-2.webp`, `tour_px1/f_005.jpg`,
`promo_3am/f_010.jpg`, `walk_6p8/f_009.jpg`, `tour_0w/f_028.jpg`, and `walk_6p8/f_000.jpg`.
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
    with open(os.path.join(BASE_DIR, "validation/mesh_landmarks_phase3.json")) as f:
        a_lms = json.load(f)["landmarks"]
    with open(os.path.join(BASE_DIR, "measurements/calibrated_cameras.json")) as f:
        cal_cams = json.load(f)

    z_g0_b = terrain_z(*uv_to_xy(-122.0, -56.0), tp) + 0.58  # ~2.75 m
    z_court_b = z_g0_b - 0.55  # ~2.20 m

    p0 = np.array([
        4.15,     # 0: h_g1
        4.05,     # 1: h_l1
        4.55,     # 2: h_l2 (up to roof cornice top)
        -123.5,   # 3: u_wing (North wing veranda front line u)
        -65.0,    # 4: v_wing (East wing veranda front line v)
        10.0,     # 5: d_ch (chamfer leg along u and v)
        17.6,     # 6: wing_len (4 veranda bays)
        7.5,      # 7: stair_w
        3.6,      # 8: stair_proj
        0.00,     # 9: stair_h_extra
        -125.0,   # 10: dome_u
        -66.5,    # 11: dome_v
        3.10,     # 12: dome_r
        2.60,     # 13: dome_drum_h
        2.55,     # 14: dome_cap_h
        -105.0,   # 15: fount_u
        -49.0,    # 16: fount_v
        -94.5,    # 17: planter_u
        -33.5,    # 18: planter_v
    ], dtype=np.float64)

    lo = np.array([3.6, 3.5, 4.0, -125.5, -67.0, 9.0, 16.0, 6.5, 2.8, -0.35, -127.5, -69.5, 2.5, 1.8, 1.8, -110.0, -54.0, -100.0, -39.0])
    hi = np.array([4.7, 4.6, 5.4, -121.5, -63.0, 11.5, 20.0, 8.8, 4.6,  0.35, -122.0, -63.5, 3.8, 3.3, 3.1, -100.0, -44.0,  -89.0, -28.0])

    def eval_L(p):
        (h_g1, h_l1, h_l2, u_w, v_w, d_ch, w_len, st_w, st_proj, st_ex,
         d_u, d_v, d_r, d_dh, d_ch_h, f_u, f_v, pl_u, pl_v) = p
        z_g0 = z_g0_b
        z_g1 = z_g0 + h_g1
        z_l1 = z_g1 + h_l1
        z_eave = z_l1 + h_l2
        z_st_top = z_eave + st_ex
        z_drum_top = z_eave + d_dh
        z_apex = z_drum_top + d_ch_h

        ch_nv = v_w + d_ch
        ch_eu = u_w + d_ch
        ch_cu = 0.5 * (u_w + ch_eu)
        ch_cv = 0.5 * (v_w + ch_nv)
        s2 = 1.0 / math.sqrt(2.0)
        n_st_v0 = ch_nv + w_len
        n_st_v1 = n_st_v0 + st_w
        e_st_u0 = ch_eu + w_len
        e_st_u1 = e_st_u0 + st_w

        return {
            "A_SE_corner_roof":    np.array(a_lms["A_SE_corner_roof"]["world_xyz"]),
            "A_SE_corner_base":    np.array(a_lms["A_SE_corner_base"]["world_xyz"]),
            "A_NE_corner_roof":    np.array(a_lms["A_NE_corner_roof"]["world_xyz"]),
            "A_Pav_S_eave":        np.array(a_lms["A_Pav_S_eave"]["world_xyz"]),
            "A_Pav_N_eave":        np.array(a_lms["A_Pav_N_eave"]["world_xyz"]),
            "A_Dome_apex":         np.array(a_lms["A_Dome_apex"]["world_xyz"]),
            "B_Ch_N_col_bot":      uvz(u_w + 0.3, ch_nv - 0.3, z_g0),
            "B_Ch_E_col_bot":      uvz(ch_eu - 0.3, v_w + 0.3, z_g0),
            "B_Ch_N_eave":         uvz(u_w + 0.6, ch_nv + 0.6, z_eave),
            "B_Ch_E_eave":         uvz(ch_eu + 0.6, v_w + 0.6, z_eave),
            "B_Portal_N_brick":    uvz(ch_cu - 5.1 * s2 + 0.4 * s2, ch_cv + 5.1 * s2 + 0.4 * s2, z_l1 + 1.85),
            "B_Portal_E_brick":    uvz(ch_cu + 5.1 * s2 + 0.4 * s2, ch_cv - 5.1 * s2 + 0.4 * s2, z_l1 + 1.85),
            "B_Portal_mid_base":   uvz(ch_cu + 0.4 * s2, ch_cv + 0.4 * s2, z_g0),
            "B_NStair_S_top":      uvz(u_w + st_proj, n_st_v0, z_st_top),
            "B_NStair_N_top":      uvz(u_w + st_proj, n_st_v1, z_st_top),
            "B_NStair_S_bot":      uvz(u_w + st_proj, n_st_v0, z_g0),
            "B_NStair_N_bot":      uvz(u_w + st_proj, n_st_v1, z_g0),
            "B_N_corner_dome":     uvz(u_w - 1.5, -23.8, z_eave + 1.15),
            "B_EStair_W_top":      uvz(e_st_u0, v_w + st_proj, z_st_top),
            "B_EStair_E_top":      uvz(e_st_u1, v_w + st_proj, z_st_top),
            "B_EStair_W_bot":      uvz(e_st_u0, v_w + st_proj, z_g0),
            "B_EStair_E_bot":      uvz(e_st_u1, v_w + st_proj, z_g0),
            "B_Dome_apex":         uvz(d_u, d_v, z_apex),
            "B_Dome_drum_L":       uvz(d_u + d_r * s2, d_v - d_r * s2, z_drum_top),
            "B_Dome_drum_R":       uvz(d_u - d_r * s2, d_v + d_r * s2, z_drum_top),
            "B_Fount_center":      uvz(f_u, f_v, z_court_b + 0.4),
            "B_Fount_apex":        uvz(f_u, f_v, z_court_b + 2.1),
            "B_Planter_center":    uvz(pl_u, pl_v, z_court_b + 0.2),
            "B_Planter_L":         uvz(pl_u + 6.0 * s2, pl_v - 6.0 * s2, z_court_b + 0.2),
            "B_Planter_R":         uvz(pl_u - 6.0 * s2, pl_v + 6.0 * s2, z_court_b + 0.2),
        }

    c100 = cal_cams["cam_block_a_campus100"]
    cams_obs = {
        "campus100": {
            "path": "references/images/official/campus-100.webp",
            "f_init": float(c100["focal_px"]),
            "init_pose": (np.array(c100["rvec"], dtype=np.float64), np.array(c100["tvec"], dtype=np.float64), float(c100["focal_px"])),
            "obs": {
                "A_SE_corner_base":    (295.0, 810.0),
                "A_SE_corner_roof":    (295.0, 578.0),
                "A_NE_corner_roof":    (1208.0, 518.0),
                "A_Pav_S_eave":        (736.0, 540.0),
                "A_Pav_N_eave":        (1010.0, 528.0),
                "A_Dome_apex":         (812.0, 456.0),
                "B_NStair_S_top":      (48.0,  652.0),
                "B_NStair_N_top":      (114.0, 648.0),
                "B_NStair_N_bot":      (120.0, 822.0),
                "B_N_corner_dome":     (228.0, 616.0),
            },
        },
        "fse4k": {
            "path": "references/images/official/fse-photo-2.webp",
            "f_init": 3600.0,
            "obs": {
                "B_Ch_E_eave":       (1306.0, 1110.0),
                "B_Ch_N_eave":       (2248.0, 1136.0),
                "B_Portal_E_brick":  (1414.0, 1250.0),
                "B_Portal_N_brick":  (2154.0, 1272.0),
                "B_NStair_S_top":    (2370.0, 900.0),
                "B_NStair_N_top":    (3090.0, 980.0),
                "B_NStair_S_bot":    (2380.0, 2130.0),
                "B_Dome_apex":       (2038.0, 588.0),
                "B_Dome_drum_L":     (1804.0, 748.0),
                "B_Dome_drum_R":     (2292.0, 748.0),
            },
        },
        "px1_f005": {
            "path": "references/images/tour_px1/f_005.jpg",
            "f_init": 950.0,
            "obs": {
                "B_Ch_E_eave":       (450.0, 174.0),
                "B_Ch_N_eave":       (845.0, 174.0),
                "B_Ch_E_col_bot":    (454.0, 526.0),
                "B_Ch_N_col_bot":    (842.0, 526.0),
                "B_Portal_E_brick":  (504.0, 247.0),
                "B_Portal_N_brick":  (782.0, 247.0),
                "B_Portal_mid_base": (643.0, 540.0),
                "B_Dome_apex":       (642.0, 37.0),
                "B_Dome_drum_L":     (722.0, 106.0),
                "B_Dome_drum_R":     (568.0, 106.0),
                "B_Fount_apex":      (644.0, 608.0),
                "B_Fount_center":    (644.0, 650.0),
            },
        },
        "3am_f010": {
            "path": "references/images/promo_3am/f_010.jpg",
            "f_init": 950.0,
            "obs": {
                "B_Ch_E_eave":       (472.0, 232.0),
                "B_Ch_N_eave":       (718.0, 230.0),
                "B_Portal_E_brick":  (508.0, 268.0),
                "B_Portal_N_brick":  (692.0, 268.0),
                "B_Portal_mid_base": (602.0, 444.0),
                "B_EStair_E_top":    (64.0,  245.0),
                "B_EStair_W_top":    (208.0, 245.0),
                "B_EStair_W_bot":    (216.0, 464.0),
                "B_NStair_S_top":    (872.0, 224.0),
                "B_NStair_N_top":    (1048.0, 200.0),
                "B_NStair_S_bot":    (874.0, 488.0),
                "B_NStair_N_bot":    (1042.0, 536.0),
                "B_Dome_apex":       (614.0, 108.0),
                "B_Dome_drum_L":     (664.0, 158.0),
                "B_Dome_drum_R":     (562.0, 158.0),
                "B_Fount_apex":      (510.0, 486.0),
            },
        },
        "0w_28": {
            "path": "references/images/tour_0w/f_028.jpg",
            "f_init": 640.0,
            "obs": {
                "B_EStair_E_top":    (184.0, 42.0),
                "B_EStair_W_top":    (262.0, 48.0),
                "B_EStair_E_bot":    (196.0, 152.0),
                "B_EStair_W_bot":    (268.0, 156.0),
                "B_Ch_E_eave":       (464.0, 40.0),
                "B_Ch_N_eave":       (588.0, 114.0),
                "B_Portal_mid_base": (502.0, 232.0),
                "B_Fount_apex":      (334.0, 298.0),
                "B_Fount_center":    (332.0, 326.0),
            },
        },
        "6p8_f009": {
            "path": "references/images/walk_6p8/f_009.jpg",
            "f_init": 580.0,
            "obs": {
                "B_Ch_E_eave":       (382.0, 165.0),
                "B_Ch_N_eave":       (492.0, 166.0),
                "B_Portal_mid_base": (436.0, 280.0),
                "B_EStair_E_top":    (166.0, 128.0),
                "B_EStair_W_top":    (256.0, 146.0),
                "B_NStair_S_top":    (606.0, 134.0),
                "B_NStair_N_top":    (718.0, 121.0),
                "B_Dome_apex":       (436.0, 108.0),
                "B_Planter_center":  (310.0, 314.0),
                "B_Planter_L":       (110.0, 336.0),
                "B_Planter_R":       (506.0, 322.0),
            },
        },
        "6p8_f000": {
            "path": "references/images/walk_6p8/f_000.jpg",
            "f_init": 580.0,
            "obs": {
                "A_SE_corner_base":    (724.0, 240.0),
                "A_SE_corner_roof":    (730.0, 186.0),
                "B_NStair_N_top":      (582.0, 200.0),
                "B_NStair_N_bot":      (576.0, 244.0),
                "B_EStair_E_top":      (336.0, 212.0),
                "B_EStair_E_bot":      (342.0, 260.0),
                "B_Portal_mid_base":   (466.0, 250.0),
                "B_Dome_apex":         (468.0, 148.0),
                "B_Fount_center":      (462.0, 282.0),
                "B_Planter_center":    (438.0, 314.0),
            },
        },
    }

    cam_meta = {}
    L0 = eval_L(p0)
    cam_keys = list(cams_obs.keys())
    init_poses = []
    for ck in cam_keys:
        sp = cams_obs[ck]
        im = cv2.imread(os.path.join(BASE_DIR, sp["path"]))
        h, w = im.shape[:2]
        names = list(sp["obs"].keys())
        p3 = np.array([L0[k] for k in names], dtype=np.float64)
        p2 = np.array([sp["obs"][k] for k in names], dtype=np.float64)
        if "init_pose" in sp:
            rv, tv, fl = sp["init_pose"]
        else:
            rv, tv, fl = solve_init_pnp(p3, p2, w, h, sp["f_init"])
        cam_meta[ck] = {"w": w, "h": h, "cx": w * 0.5, "cy": h * 0.5, "names": names, "p2": p2}
        init_poses.append((rv, tv, fl))
        pr = project_pts(p3, rv, tv, fl, w * 0.5, h * 0.5)
        rms = float(np.sqrt(np.mean(np.sum((pr - p2) ** 2, axis=1))))
        print(f"[Init] {ck:12s}: f={fl*36/w:5.1f}mm  RMS={rms:5.2f}px")

    n_p = len(p0)
    x0 = [p0]; x_lo = [lo]; x_hi = [hi]
    for ck, (rv, tv, fl) in zip(cam_keys, init_poses):
        w = cam_meta[ck]["w"]
        x0.append(np.concatenate([rv, tv, [math.log(fl)]]))
        x_lo.append(np.concatenate([rv - 0.6, tv - 40.0, [math.log(0.45 * w)]]))
        x_hi.append(np.concatenate([rv + 0.6, tv + 40.0, [math.log(2.50 * w)]]))
    x0 = np.concatenate(x0); x_lo = np.concatenate(x_lo); x_hi = np.concatenate(x_hi)

    def residuals(x):
        p = x[:n_p]
        L = eval_L(p)
        res = []
        idx = n_p
        for ck in cam_keys:
            m = cam_meta[ck]
            rv = x[idx:idx+3]; tv = x[idx+3:idx+6]; fl = math.exp(x[idx+6]); idx += 7
            p3 = np.array([L[k] for k in m["names"]], dtype=np.float64)
            pr = project_pts(p3, rv, tv, fl, m["cx"], m["cy"])
            res.append(((pr - m["p2"]) * (1280.0 / m["w"])).ravel())
        res.append(np.array([(p[10] - (p[3] - 1.5)) * 0.4, (p[11] - (p[4] - 1.5)) * 0.4]))
        return np.concatenate(res)

    sol = least_squares(residuals, x0, bounds=(x_lo, x_hi), loss="soft_l1", f_scale=4.0, max_nfev=500)
    p_opt = sol.x[:n_p]
    names_p = [
        "h_g1", "h_l1", "h_l2", "u_wing", "v_wing", "d_ch", "wing_len",
        "stair_w", "stair_proj", "stair_h_extra",
        "dome_u", "dome_v", "dome_r", "dome_drum_h", "dome_cap_h",
        "fount_u", "fount_v", "planter_u", "planter_v",
    ]
    print("\n=== Solved Block B Parameters ===")
    out = {}
    for nm, val in zip(names_p, p_opt):
        out[nm] = round(float(val), 3)
        print(f"  {nm:16s} = {val:8.3f} m")
    eave_total = p_opt[0] + p_opt[1] + p_opt[2]
    dome_apex_rel = eave_total + p_opt[13] + p_opt[14]
    print(f"  total_eave_rel_g0 = {eave_total:.3f} m | dome_apex_rel_g0 = {dome_apex_rel:.3f} m")
    print(f"  chamfer_w         = {p_opt[5]*math.sqrt(2):.3f} m")
    print(f"  North stair v     = [{p_opt[4]+p_opt[5]+p_opt[6]:.2f}, {p_opt[4]+p_opt[5]+p_opt[6]+p_opt[7]:.2f}]")
    print(f"  East stair u      = [{p_opt[3]+p_opt[5]+p_opt[6]:.2f}, {p_opt[3]+p_opt[5]+p_opt[6]+p_opt[7]:.2f}]")

    idx = n_p
    L_opt = eval_L(p_opt)
    solved_cams = {}
    for ck in cam_keys:
        m = cam_meta[ck]
        rv = sol.x[idx:idx+3]; tv = sol.x[idx+3:idx+6]; fl = math.exp(sol.x[idx+6]); idx += 7
        p3 = np.array([L_opt[k] for k in m["names"]], dtype=np.float64)
        pr = project_pts(p3, rv, tv, fl, m["cx"], m["cy"])
        rms = float(np.sqrt(np.mean(np.sum((pr - m["p2"]) ** 2, axis=1))))
        R, _ = cv2.Rodrigues(rv)
        Cw = -(R.T @ tv)
        u_c, v_c = xy_to_uv(Cw[0], Cw[1])
        print(f"[Bundle] {ck:12s}: f={fl*36/m['w']:5.1f}mm C_uvz=({u_c:6.1f},{v_c:6.1f},{Cw[2]:5.2f}) RMS={rms:5.2f}px ({100*rms/m['w']:.2f}%W)")
        solved_cams[ck] = (rv, tv, fl, m["cx"], m["cy"])

    # Project 0w_28 (steep overhead courtyard!) onto ground plane z = z_court_b
    for ck, img_rel, out_name, u0, u1, v0, v1 in [
        ("0w_28", "references/images/tour_0w/f_028.jpg", "ortho_block_b_0w28_uv.png", -128.0, -82.0, -70.0, -24.0),
        ("6p8_f000", "references/images/walk_6p8/f_000.jpg", "ortho_block_b_garden_uv.png", -128.0, -76.0, -70.0, -18.0),
    ]:
        im = cv2.imread(os.path.join(BASE_DIR, img_rel))
        rv, tv, fl, cx, cy = solved_cams[ck]
        PPM = 15.0
        W_o = int((u1 - u0) * PPM)
        H_o = int((v1 - v0) * PPM)
        us = np.linspace(u0, u1, W_o)
        vs = np.linspace(v1, v0, H_o)
        uu, vv = np.meshgrid(us, vs)
        c30, s30 = math.cos(math.radians(30.0)), math.sin(math.radians(30.0))
        xx = uu * c30 - vv * s30
        yy = uu * s30 + vv * c30
        zz = np.full_like(xx, z_court_b)
        pts_grid = np.stack([xx, yy, zz], axis=-1).reshape(-1, 1, 3)
        K = np.array([[fl, 0.0, cx], [0.0, fl, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        proj, _ = cv2.projectPoints(pts_grid, rv, tv, K, None)
        map_xy = proj.reshape(H_o, W_o, 2).astype(np.float32)
        ortho = cv2.remap(im, map_xy[:, :, 0], map_xy[:, :, 1], cv2.INTER_LINEAR, borderValue=(0, 0, 0))
        for u in range(int(u0), int(u1), 2):
            xp = int(round((u - u0) * PPM))
            cv2.line(ortho, (xp, 0), (xp, H_o), (255, 200, 0) if u % 10 == 0 else (100, 90, 0), 1)
            if u % 10 == 0:
                cv2.putText(ortho, f"u={u}", (xp + 2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 220, 0), 1)
        for v in range(int(v0), int(v1), 2):
            yp = int(round((v1 - v) * PPM))
            cv2.line(ortho, (0, yp), (W_o, yp), (0, 255, 255) if v % 10 == 0 else (0, 90, 90), 1)
            if v % 10 == 0:
                cv2.putText(ortho, f"v={v}", (4, yp - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
        cv2.imwrite(os.path.join(OUT_DIR, out_name), ortho)
        print(f"Wrote {out_name}")

    with open(os.path.join(OUT_DIR, "block_b_bundle_solution.json"), "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
