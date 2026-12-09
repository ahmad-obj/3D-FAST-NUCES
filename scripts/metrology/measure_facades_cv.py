#!/usr/bin/env python3
"""
Phase 2.2b — OpenCV facade brightness/edge-profile extractor & visual ruler generator.
Produces rectified crops + horizontal/vertical edge/intensity plots + peak tables
for Block A, Block B, Block C, and Block D from calibrated high-res photos.
"""
import json
import os
import cv2
import numpy as np
from scipy.signal import find_peaks

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(BASE_DIR, "validation", "metrology")


def annotate_grid_crop(img_path, x0, y0, x1, y1, title, out_name, h_step=50, v_step=25):
    im = cv2.imread(img_path)
    H, W = im.shape[:2]
    x0, y0 = max(0, int(x0 * W)), max(0, int(y0 * H))
    x1, y1 = min(W, int(x1 * W)), min(H, int(y1 * H))
    crop = im[y0:y1, x0:x1].copy()
    ch, cw = crop.shape[:2]
    # Upscale small crops for crisp legibility
    scale = 2.0 if cw < 1400 else 1.0
    if scale != 1.0:
        crop = cv2.resize(crop, (int(cw * scale), int(ch * scale)), interpolation=cv2.INTER_CUBIC)
    nh, nw = crop.shape[:2]
    # Overlay faint coordinate grid with normalized % [0..1000] and px
    vis = crop.copy()
    for gx in range(0, nw, max(40, int(nw / 20))):
        cv2.line(vis, (gx, 0), (gx, nh), (0, 255, 255), 1)
        px_orig = x0 + gx / scale
        cv2.putText(vis, f"{int(round(px_orig))}", (gx + 2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
    for gy in range(0, nh, max(30, int(nh / 16))):
        cv2.line(vis, (0, gy), (nw, gy), (255, 200, 0), 1)
        py_orig = y0 + gy / scale
        cv2.putText(vis, f"{int(round(py_orig))}", (4, gy + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 220, 0), 1)
    blended = cv2.addWeighted(crop, 0.72, vis, 0.28, 0)
    cv2.putText(blended, f"{title} ({W}x{H})", (10, nh - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    out_p = os.path.join(OUT_DIR, out_name)
    cv2.imwrite(out_p, blended)
    return out_p, (W, H)


def profile_peaks(img_path, rx0, ry0, rx1, ry1):
    im = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
    H, W = im.shape
    x0, y0, x1, y1 = int(rx0 * W), int(ry0 * H), int(rx1 * W), int(ry1 * H)
    roi = im[y0:y1, x0:x1].astype(np.float32)
    # Dark window columns -> low column mean
    col_mean = roi.mean(axis=0)
    inv_col = col_mean.max() - col_mean
    peaks_x, _ = find_peaks(inv_col, distance=max(8, (x1 - x0) // 30), prominence=np.std(inv_col) * 0.45)
    # Floor bands -> high horizontal gradient / bright slab edge
    gy = np.abs(cv2.Sobel(roi, cv2.CV_32F, 0, 1, ksize=3)).mean(axis=1)
    peaks_y, _ = find_peaks(gy, distance=max(8, (y1 - y0) // 20), prominence=np.std(gy) * 0.6)
    return {
        "image_wh": [W, H],
        "roi_px": [x0, y0, x1, y1],
        "dark_window_col_peaks_px": [int(x0 + p) for p in peaks_x],
        "horiz_slab_edge_peaks_px": [int(y0 + p) for p in peaks_y],
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    results = {}

    # 1. Block A full-res axial fsm-photo-3.webp + promo_3am/f_003.jpg
    annotate_grid_crop(
        os.path.join(BASE_DIR, "references/images/official/fsm-photo-3.webp"),
        0.05, 0.08, 0.95, 0.86, "Block A Axial (fsm-photo-3 4K)", "grid_block_a_4k.png"
    )
    annotate_grid_crop(
        os.path.join(BASE_DIR, "references/images/promo_3am/f_003.jpg"),
        0.10, 0.25, 0.85, 0.85, "Block A Full Elevation (promo_3am/f_003)", "grid_block_a_full.png"
    )
    results["block_a_full"] = profile_peaks(
        os.path.join(BASE_DIR, "references/images/promo_3am/f_003.jpg"), 0.14, 0.43, 0.80, 0.72
    )

    # 2. Block B axial courtyard fse-photo-2.webp + tour_px1/f_005.jpg
    annotate_grid_crop(
        os.path.join(BASE_DIR, "references/images/official/fse-photo-2.webp"),
        0.02, 0.05, 0.98, 0.92, "Block B Courtyard (fse-photo-2 4K)", "grid_block_b_4k.png"
    )
    annotate_grid_crop(
        os.path.join(BASE_DIR, "references/images/tour_px1/f_005.jpg"),
        0.0, 0.04, 1.0, 0.85, "Block B Full Wing Elevation (tour_px1/f_005)", "grid_block_b_full.png"
    )

    # 3. Block C & Block D straight-on elevation promo_3am/f_004.jpg + Block C solo tour_px1/f_006.jpg
    annotate_grid_crop(
        os.path.join(BASE_DIR, "references/images/promo_3am/f_004.jpg"),
        0.06, 0.24, 0.93, 0.82, "Block D (L) + C (R) North (promo_3am/f_004)", "grid_block_cd_full.png"
    )
    annotate_grid_crop(
        os.path.join(BASE_DIR, "references/images/tour_px1/f_006.jpg"),
        0.15, 0.16, 0.75, 0.88, "Block C Detail (tour_px1/f_006)", "grid_block_c_detail.png"
    )
    results["block_d_north"] = profile_peaks(
        os.path.join(BASE_DIR, "references/images/promo_3am/f_004.jpg"), 0.08, 0.30, 0.50, 0.74
    )
    results["block_c_north"] = profile_peaks(
        os.path.join(BASE_DIR, "references/images/promo_3am/f_004.jpg"), 0.56, 0.29, 0.91, 0.74
    )

    with open(os.path.join(OUT_DIR, "profile_peaks.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
