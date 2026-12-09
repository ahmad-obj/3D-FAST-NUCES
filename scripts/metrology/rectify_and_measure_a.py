#!/usr/bin/env python3
"""Phase 3.1/3.2 — Homography Rectification & Metric Metrology for Block A & FSM Courtyard."""
import json
import os
import cv2
import numpy as np
from scipy.signal import find_peaks

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(BASE_DIR, "validation", "metrology")
os.makedirs(OUT_DIR, exist_ok=True)


def rectify_block_a_east():
    # 1. promo_3am/f_003.jpg (1280x720) — full East facade from SE corner to NE corner
    # Known OSM span along East facade: SE=(-121.10, -19.94) to NE=(-120.40, +55.91) -> length = 75.85 m
    # Let local facade coordinate s in [0, 75.85] (S to N), and let's solve height H_eave using pixel aspect ratio
    # Wait: in f_003.jpg, camera is nearly frontal-aerial. Let's refine corner pixels via gradient snap or direct inspection.
    im_full = cv2.imread(os.path.join(BASE_DIR, "references/images/promo_3am/f_003.jpg"))

    # Inspect horizontal pixel span vs vertical pixel span at center & ends
    # From grid_block_a_full.png:
    # SE cornice outer top edge: ~(168, 388), SE plinth base: ~(182, 578)
    # NE cornice outer top edge: ~(1012, 381), NE plinth base: ~(996, 578)
    # Note: roof overhang projects +0.9m past wall, so let's map wall plane corners (just under overhang or wall edges):
    # SE wall outer corner at L3 top (under cornice): ~(173, 397), at G base: ~(182, 576)
    # NE wall outer corner at L3 top (under cornice): ~(1005, 390), at G base: ~(996, 576)
    # Let's first verify pixel coordinates by saving a zoomed crop around SE, NE, and Center in f_003.jpg and fsm-photo-3.webp
    src_f003 = np.array([
        [182.0, 576.0],   # SE wall base (s=0, z=0)
        [996.0, 576.0],   # NE wall base (s=75.85, z=0)
        [1005.0, 390.0],  # NE wall top under cornice (s=75.85, z=H)
        [173.0, 397.0],   # SE wall top under cornice (s=0, z=H)
    ], dtype=np.float32)

    # First estimate H_wall from mean pixel height / pixel width * 75.85m
    w_px = 0.5 * ((996 - 182) + (1005 - 173))  # ~823 px
    h_px = 0.5 * ((576 - 397) + (576 - 390))   # ~182.5 px
    # Note: camera pitches slightly down (~10 deg), so vertical scale is foreshortened by cos(pitch) ~ 0.985,
    # and roof/wall depth at Center Pavilion projects slightly. Let's check exact ratio in axial eye-level fsm-photo-3.webp!
    print(f"f_003 rough wall span: w={w_px:.1f}px, h={h_px:.1f}px, ratio h/w={h_px/w_px:.4f} -> ~{75.85*h_px/w_px:.2f}m")

    # Save rectified preview of f_003 at 20 px/m (width = 1517, height = 400)
    PPM = 20.0
    W_out = int(round(75.85 * PPM))
    # Map s=0..75.85 to x=50..50+W_out, and H_wall tentatively 16.5m -> y_bot=380, y_top=380 - 16.5*PPM
    H_tent = 16.0
    dst_f003 = np.array([
        [50.0, 380.0],
        [50.0 + W_out, 380.0],
        [50.0 + W_out, 380.0 - H_tent * PPM],
        [50.0, 380.0 - H_tent * PPM],
    ], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src_f003, dst_f003)
    rect = cv2.warpPerspective(im_full, M, (W_out + 100, 440))
    # Draw metric ruler every 2m horizontally and 1m vertically
    for m in range(0, 78, 2):
        xp = int(round(50.0 + m * PPM))
        cv2.line(rect, (xp, 0), (xp, 440), (0, 255, 255), 1)
        if m % 4 == 0:
            cv2.putText(rect, f"{m}", (xp + 2, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    for zm in range(0, 20, 1):
        yp = int(round(380.0 - zm * PPM))
        if 0 <= yp < 440:
            cv2.line(rect, (0, yp), (W_out + 100, yp), (255, 200, 0), 1)
            cv2.putText(rect, f"{zm}m", (4, yp - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 220, 0), 1)
    cv2.imwrite(os.path.join(OUT_DIR, "rect_block_a_f003.png"), rect)
    print("Wrote rect_block_a_f003.png")

    # 2. Also rectify fsm-photo-3.webp (3840x2160) using the two tall outer columns & L3 windows!
    # Look at grid_block_a_4k.png:
    # Let's map outer wing L3 windows & tall columns + horizontal floor bands.
    # Let's detect horizontal & vertical intensity profiles in fsm-photo-3.webp directly!
    im4k = cv2.imread(os.path.join(BASE_DIR, "references/images/official/fsm-photo-3.webp"))
    gray = cv2.cvtColor(im4k, cv2.COLOR_BGR2GRAY).astype(np.float32)
    # L3 window row in fsm-photo-3.webp is around y=[580, 820]
    # L2 window row is around y=[1050, 1250]
    # L1 window row is around y=[1380, 1580]
    l3_band = gray[610:770, :].mean(axis=0)
    # Dark windows = peaks in (max - l3_band)
    inv_l3 = l3_band.max() - l3_band
    peaks_x, _ = find_peaks(inv_l3, distance=140, prominence=18.0)
    print("fsm-photo-3 L3 window dark centers x_px:", peaks_x.tolist(), "count:", len(peaks_x))
    if len(peaks_x) >= 3:
        diffs = np.diff(peaks_x)
        print("  spacings px:", diffs.tolist())

    # Vertical floor profile on South wing (x=[200..900]) and North wing (x=[3000..3700])
    for label, x0, x1 in [("SouthWing", 200, 900), ("NorthWing", 3000, 3700)]:
        row_mean = gray[450:1950, x0:x1].mean(axis=1)
        gy = np.abs(cv2.Sobel(gray[450:1950, x0:x1], cv2.CV_32F, 0, 1, ksize=5)).mean(axis=1)
        py, _ = find_peaks(gy, distance=35, prominence=np.std(gy) * 0.7)
        print(f"fsm-photo-3 {label} horiz edge peaks y_px:", [int(450 + p) for p in py])


if __name__ == "__main__":
    rectify_block_a_east()
