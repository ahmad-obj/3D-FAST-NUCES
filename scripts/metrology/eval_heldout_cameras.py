#!/usr/bin/env python3
"""
Phase 2 Independent Held-Out Camera Verification.
Calibrates camera pose & focal length ONLY against held-out campus photographs
that were NOT included in the training bundle (campus_parameters.json stays frozen).
Outputs measurements/heldout_cameras.json with unbiased held-out reprojection errors.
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

from core.gis_loader import load_scene_data, load_campus_parameters, uv_to_xy, terrain_z


def uvz(u, v, z):
    x, y = uv_to_xy(u, v)
    return np.array([x, y, z], dtype=np.float64)


def solve_cam_only_pnp(pts3d, pts2d, w, h, f_init):
    cx, cy = w * 0.5, h * 0.5
    best = None
    for fl in (f_init * 0.75, f_init, f_init * 1.3):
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
                pr, _ = cv2.projectPoints(pts3d.reshape(-1, 1, 3), rv, tv, K, None)
                rms = float(np.sqrt(np.mean(np.sum((pr.reshape(-1, 2) - pts2d) ** 2, axis=1))))
                if best is None or rms < best[0]:
                    best = (rms, rv.reshape(3), tv.reshape(3), fl)
            except Exception:
                continue
    assert best is not None, "PnP failed on held-out camera"
    _, rv0, tv0, f0 = best

    # Refine only (rvec, tvec, focal) keeping 3D geometry strictly frozen
    x0 = np.concatenate([rv0, tv0, [min(max(f0, 0.70 * w), 1.45 * w)]])
    lb = np.array([-np.inf]*6 + [0.65 * w])
    ub = np.array([np.inf]*6 + [1.50 * w])

    def res(x):
        rv, tv, fl = x[:3], x[3:6], x[6]
        K = np.array([[fl, 0.0, cx], [0.0, fl, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
        pr, _ = cv2.projectPoints(pts3d.reshape(-1, 1, 3), rv, tv, K, None)
        return (pr.reshape(-1, 2) - pts2d).ravel()

    sol = least_squares(res, x0, bounds=(lb, ub), loss="soft_l1", f_scale=4.0, max_nfev=300)
    rv, tv, fl = sol.x[:3], sol.x[3:6], float(sol.x[6])
    K = np.array([[fl, 0.0, cx], [0.0, fl, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    pr, _ = cv2.projectPoints(pts3d.reshape(-1, 1, 3), rv, tv, K, None)
    pr = pr.reshape(-1, 2)
    errs = np.linalg.norm(pr - pts2d, axis=1)
    R, _ = cv2.Rodrigues(rv)
    C_w = -(R.T @ tv)
    return {
        "rvec": rv.tolist(),
        "tvec": tv.tolist(),
        "R_world_to_cam": R.tolist(),
        "cam_pos_world_xyz": [round(float(v), 3) for v in C_w],
        "focal_px": round(fl, 2),
        "focal_35mm_equiv": round(fl * 36.0 / w, 2),
        "cx": cx,
        "cy": cy,
        "reproj_rms_px": round(float(np.sqrt(np.mean(errs ** 2))), 2),
        "reproj_max_px": round(float(np.max(errs)), 2),
        "proj": pr,
        "errs": errs,
    }


def main():
    data = load_scene_data()
    tp = data["terrain_plane"]
    params = load_campus_parameters()
    bA = params["buildings"]["Block_A_FSM"]
    bB = params["buildings"]["Block_B_FSE"]

    # Block A coordinates exactly from frozen campus_parameters.json
    fpA = bA["footprint_uv"]
    ucA, vcA, suA, svA = fpA["uc"], fpA["vc"], fpA["su"], fpA["sv"]
    uA_max = ucA + suA * 0.5
    vA_min, vA_max = vcA - svA * 0.5, vcA + svA * 0.5
    z0A = terrain_z(*uv_to_xy(ucA, vcA), tp) + bA["plinth_offset_m"]
    z_g0A = z0A + bA["plinth_step_h_m"]
    hsA = bA["heights_above_plinth_m"]
    z_g1A = z_g0A + hsA["g_h"]
    z_l1A = z_g1A + hsA["l1_h"]
    z_l2A = z_l1A + hsA["l2_h"]
    z_l3A = z_l2A + hsA["l3_h"]
    z_roofA = z_l3A + hsA["roof_overhang_h"]
    dmA = bA["dome"]
    z_dome_apexA = z_roofA + 0.25 + dmA["drum_h_m"] + 0.28 + dmA["cap_h_m"]
    cp_hw = bA["bay_layout"]["center_pavilion_width_m"] * 0.5
    pot_hw = bA["bay_layout"]["portal_outer_width_m"] * 0.5
    open_hw = bA["bay_layout"]["portal_opening_width_m"] * 0.5

    # Block B coordinates from frozen campus_parameters.json
    z0B = terrain_z(*uv_to_xy(-122.0, -56.0), tp) + 0.35
    hsB = bB["heights_above_plinth_m"]
    z_g0B = z0B + hsB["plinth_h"]
    z_roofB = z_g0B + hsB["g_h"] + hsB["l1_h"] + hsB["l2_h"]
    stN = bB["courtyard_geometry"]["stair_tower_north_uv"]

    heldout_specs = {
        "heldout_block_a_axial": {
            "image": "references/images/promo_3am/f_022.jpg",
            "f_init": 1000.0,
            "obs": {
                "A_pav_roof_S":     (uvz(uA_max + 1.15, vcA - cp_hw - 0.9, z_roofA + 0.12), [392, 134]),
                "A_pav_roof_N":     (uvz(uA_max + 1.15, vcA + cp_hw + 0.9, z_roofA + 0.12), [886, 146]),
                "A_pav_soffit_S":   (uvz(uA_max + 1.05, vcA - cp_hw - 0.3, z_l2A - 0.25),   [396, 224]),
                "A_pav_soffit_N":   (uvz(uA_max + 1.05, vcA + cp_hw + 0.3, z_l2A - 0.25),   [880, 232]),
                "A_col_N_top":      (uvz(uA_max + 0.55, vcA + cp_hw, z_l2A - 0.25),         [841, 240]),
                "A_col_N_bot":      (uvz(uA_max + 0.55, vcA + cp_hw, z_g0A),                [830, 444]),
                "A_portal_top_S":   (uvz(uA_max + 1.09, vcA - pot_hw, z_l2A + 0.35),        [522, 233]),
                "A_portal_top_N":   (uvz(uA_max + 1.09, vcA + pot_hw, z_l2A + 0.35),        [736, 234]),
                "A_portal_open_S":  (uvz(uA_max + 0.00, vcA - open_hw, z_g0A),              [582, 439]),
                "A_portal_open_N":  (uvz(uA_max + 0.00, vcA + open_hw, z_g0A),              [662, 439]),
                "A_dome_apex":      (uvz(dmA["center_u"], dmA["center_v"], z_dome_apexA),   [624, 83]),
                "A_dome_base_S":    (uvz(dmA["center_u"], dmA["center_v"] - dmA["radius_m"], z_roofA), [550, 140]),
                "A_dome_base_N":    (uvz(dmA["center_u"], dmA["center_v"] + dmA["radius_m"], z_roofA), [705, 141]),
            },
        },
        "heldout_courtyard_ab": {
            "image": "references/images/walk_omh/f_013.jpg",
            "f_init": 620.0,
            "obs": {
                "B_stairN_roof_SE": (uvz(stN[0] + 4.10, stN[1] - 4.10, z_roofB + 0.75),     [48, 56]),
                "B_stairN_roof_NE": (uvz(stN[0] + 4.10, stN[1] + 4.10, z_roofB + 0.75),     [135, 92]),
                "B_stairN_pier_NE": (uvz(stN[0] + 3.65, stN[1] + 3.65, z_g0B),              [128, 281]),
                "B_stairN_pier_SE": (uvz(stN[0] + 3.65, stN[1] - 3.65, z_g0B),              [40, 287]),
                "A_SE_roof":        (uvz(uA_max + 0.90, vA_min - 0.90, z_roofA),            [216, 86]),
                "A_SE_l2":          (uvz(uA_max, vA_min, z_l1A),                            [215, 200]),
                "A_pav_roof_S":     (uvz(uA_max + 1.15, vcA - cp_hw - 0.9, z_roofA + 0.12), [373, 133]),
                "A_portal_top_S":   (uvz(uA_max + 1.09, vcA - pot_hw, z_l2A + 0.35),        [388, 163]),
                "A_portal_bot_S":   (uvz(uA_max + 1.09, vcA - pot_hw, z_g0A),               [391, 236]),
                "A_dome_apex":      (uvz(dmA["center_u"], dmA["center_v"], z_dome_apexA),   [358, 103]),
                "A_NE_roof":        (uvz(uA_max + 0.90, vA_max + 0.90, z_roofA),            [451, 167]),
            },
        },
    }

    out = {}
    for cname, spec in heldout_specs.items():
        img = cv2.imread(os.path.join(BASE_DIR, spec["image"]))
        h, w = img.shape[:2]
        names = list(spec["obs"].keys())
        pts3d = np.array([spec["obs"][k][0] for k in names], dtype=np.float64)
        pts2d = np.array([spec["obs"][k][1] for k in names], dtype=np.float64)
        res = solve_cam_only_pnp(pts3d, pts2d, w, h, spec["f_init"])
        lms = {}
        for i, k in enumerate(names):
            lms[k] = {
                "obs_px": pts2d[i].tolist(),
                "proj_px": [round(float(res["proj"][i, 0]), 1), round(float(res["proj"][i, 1]), 1)],
                "err_px": round(float(res["errs"][i]), 2),
            }
        out[cname] = {
            "image": spec["image"],
            "width": w,
            "height": h,
            "focal_px": res["focal_px"],
            "focal_35mm_equiv": res["focal_35mm_equiv"],
            "cx": res["cx"],
            "cy": res["cy"],
            "rvec": res["rvec"],
            "tvec": res["tvec"],
            "R_world_to_cam": res["R_world_to_cam"],
            "cam_pos_world_xyz": res["cam_pos_world_xyz"],
            "reproj_rms_px": res["reproj_rms_px"],
            "reproj_max_px": res["reproj_max_px"],
            "landmarks": lms,
        }
        print(f"[held-out] {cname}: w={w}x{h}, f={res['focal_35mm_equiv']}mm eq, RMS={res['reproj_rms_px']} px, max={res['reproj_max_px']} px")

    out_path = os.path.join(BASE_DIR, "measurements", "heldout_cameras.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
