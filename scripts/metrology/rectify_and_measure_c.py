#!/usr/bin/env python3
"""Phase 5.1 — Homography Rectification & Metric Metrology for Block C (North, East, West) & Plaza."""
import json
import os
import cv2
import numpy as np
from scipy.signal import find_peaks

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(BASE_DIR, "validation", "metrology")
os.makedirs(OUT_DIR, exist_ok=True)


def rectify_and_measure_north():
    """Rectify drone_wm8/frame_020.jpg (1280x720) onto Block C North facade plane (su = 62.70 m)."""
    im = cv2.imread(os.path.join(BASE_DIR, "references/images/drone_wm8/frame_020.jpg"))
    su = 62.70  # OSM 1213959846 u in [-72.17, -9.47]
    # Note: in wm8/frame_020, LEFT = East (u=-9.47), RIGHT = West (u=-72.17)
    # 4 corner points on front v_max = -54.96 plane (base at plaza, L7 parapet top):
    src = np.array([
        [201.0, 667.0],   # East base (s=0 -> u=-9.47)
        [1061.0, 633.0],  # West base (s=62.70 -> u=-72.17)
        [1054.0, 160.0],  # West L7 parapet top
        [194.0, 158.0],   # East L7 parapet top
    ], dtype=np.float32)

    w_px = 0.5 * ((1061.0 - 201.0) + (1054.0 - 194.0))  # ~860.0 px
    h_px = 0.5 * ((667.0 - 158.0) + (633.0 - 160.0))    # ~491.0 px
    # Initial height estimate from frontal aspect ratio (refined by 3D bundle adjustment next)
    H_est = su * (h_px / w_px)
    PPM = 24.0
    W_out = int(round(su * PPM))
    H_out_px = int(round(H_est * PPM))
    pad_x, pad_top, pad_bot = 60, 140, 80

    dst = np.array([
        [pad_x, pad_top + H_out_px],
        [pad_x + W_out, pad_top + H_out_px],
        [pad_x + W_out, pad_top],
        [pad_x, pad_top],
    ], dtype=np.float32)

    M = cv2.getPerspectiveTransform(src, dst)
    out_w, out_h = W_out + 2 * pad_x, H_out_px + pad_top + pad_bot
    rect = cv2.warpPerspective(im, M, (out_w, out_h), flags=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(rect, cv2.COLOR_BGR2GRAY).astype(np.float32)

    # Extract dark window column peaks in rectified coordinates (s in meters from East u=-9.47)
    def detect_cols(z_frac0, z_frac1, min_dist_m=1.4, prom=12.0):
        y0 = int(pad_top + (1.0 - z_frac1) * H_out_px)
        y1 = int(pad_top + (1.0 - z_frac0) * H_out_px)
        prof = gray[y0:y1, pad_x:pad_x + W_out].mean(axis=0)
        inv = prof.max() - prof
        pk, _ = find_peaks(inv, distance=int(min_dist_m * PPM), prominence=prom)
        s_m = [round(p / PPM, 3) for p in pk]
        u_m = [round(-9.47 - p / PPM, 3) for p in pk]
        return s_m, u_m

    # Extract white vertical truss posts (bright spikes over dark G+L1 windows)
    y_post0 = int(pad_top + 0.80 * H_out_px)
    y_post1 = int(pad_top + 0.99 * H_out_px)
    post_prof = gray[y_post0:y_post1, pad_x:pad_x + W_out].mean(axis=0)
    pk_posts, _ = find_peaks(post_prof, distance=int(3.2 * PPM), prominence=10.0)

    g_s, g_u = detect_cols(0.05, 0.19, min_dist_m=1.8, prom=18.0)
    l3_s, l3_u = detect_cols(0.32, 0.42, min_dist_m=1.8, prom=14.0)
    l4_s, l4_u = detect_cols(0.43, 0.53, min_dist_m=1.8, prom=14.0)
    l6_s, l6_u = detect_cols(0.68, 0.78, min_dist_m=1.8, prom=12.0)

    # Vertical floor slab edge peaks across central region
    center_roi = gray[pad_top - 60:pad_top + H_out_px + 20, pad_x + int(14 * PPM):pad_x + int(48 * PPM)]
    gy = np.abs(cv2.Sobel(center_roi, cv2.CV_32F, 0, 1, ksize=5)).mean(axis=1)
    pk_y, _ = find_peaks(gy, distance=int(1.2 * PPM), prominence=np.std(gy) * 0.55)
    z_edges = [round((pad_top + H_out_px - (pad_top - 60 + p)) / PPM, 3) for p in pk_y]

    # Draw metric grid & save rectified reference sheet
    vis = rect.copy()
    for m in range(0, 64, 2):
        xp = int(round(pad_x + m * PPM))
        col = (0, 255, 255) if m % 10 == 0 else (180, 180, 0)
        cv2.line(vis, (xp, 0), (xp, out_h), col, 1)
        if m % 4 == 0:
            cv2.putText(vis, f"s={m}", (xp + 2, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
            cv2.putText(vis, f"u={-9.5-m:.1f}", (xp + 2, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (200, 255, 200), 1)
    for zm in range(0, 42, 2):
        yp = int(round(pad_top + H_out_px - zm * PPM))
        if 0 <= yp < out_h:
            cv2.line(vis, (0, yp), (out_w, yp), (255, 200, 0), 1)
            cv2.putText(vis, f"z~{zm}m", (6, yp - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 220, 0), 1)

    cv2.imwrite(os.path.join(OUT_DIR, "rect_block_c_north_wm8.png"), vis)

    out = {
        "wm8_020_aspect_height_est_m": round(H_est, 3),
        "g_l1_colonnade_s_m": g_s,
        "g_l1_colonnade_u_m": g_u,
        "g_l1_spacings_m": [round(g_s[i+1] - g_s[i], 3) for i in range(len(g_s) - 1)],
        "truss_posts_s_m": [round(p / PPM, 3) for p in pk_posts],
        "truss_posts_u_m": [round(-9.47 - p / PPM, 3) for p in pk_posts],
        "l3_windows_s_m": l3_s,
        "l3_windows_u_m": l3_u,
        "l4_windows_s_m": l4_s,
        "l4_windows_u_m": l4_u,
        "l4_spacings_m": [round(l4_s[i+1] - l4_s[i], 3) for i in range(len(l4_s) - 1)],
        "l6_windows_s_m": l6_s,
        "l6_windows_u_m": l6_u,
        "horiz_edges_z_est_m": sorted(z_edges),
    }
    with open(os.path.join(OUT_DIR, "block_c_rect_metrics.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    rectify_and_measure_north()
