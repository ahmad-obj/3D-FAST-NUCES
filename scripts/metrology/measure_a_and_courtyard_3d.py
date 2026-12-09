#!/usr/bin/env python3
"""Phase 3.2 — Measure Block A exact vertical divisions, 3D SfM heights, and rectified FSM Courtyard (u, v)."""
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


def measure_block_a_fsm4k_verticals():
    """Measure exact horizontal & vertical proportions of Block A from 3840x2160 axial fsm-photo-3.webp."""
    im = cv2.imread(os.path.join(BASE_DIR, "references/images/official/fsm-photo-3.webp"))
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    H, W = gray.shape

    # In fsm-photo-3.webp, camera is axial looking -u toward Center Pavilion.
    # Let's extract horizontal spacing of L3 windows across the full 3840px width:
    # From visual inspection of grid_block_a_4k.png:
    # Center wide window is around x=1965 (3-pane).
    # Let's check vertical Sobel edges & intensity in L3 window row (y=600..770)
    band = gray[620:760, :].mean(axis=0)
    # Threshold dark windows (intensity < 68)
    dark = (band < 68).astype(np.uint8)
    # Find connected components
    wins = []
    in_w = False
    x0 = 0
    for x in range(W):
        if dark[x] and not in_w:
            in_w = True; x0 = x
        elif not dark[x] and in_w:
            in_w = False
            if x - x0 > 55:
                wins.append((x0, x, 0.5 * (x0 + x), x - x0))
    if in_w and W - x0 > 55:
        wins.append((x0, W, 0.5 * (x0 + W), W - x0))
    print("\n=== fsm-photo-3.webp (3840x2160) L3 Windows Detected ===")
    for i, (a, b, c, w) in enumerate(wins):
        print(f"  win[{i:2d}]: x=[{a:4d}, {b:4d}] center={c:6.1f} width={w:3d}px")
    centers = [w[2] for w in wins]
    if len(centers) >= 2:
        diffs = [round(centers[i+1] - centers[i], 1) for i in range(len(centers)-1)]
        print("  center-to-center diffs (px):", diffs)

    # Also measure vertical Y coordinates at Center Pavilion (x=1050..2900) and Wings (x=100..900, 3050..3800)
    # Using sharp horizontal gradient profile
    for name, xa, xb in [("SouthWing_x100_900", 150, 900), ("NorthWing_x3050_3750", 3050, 3750), ("CenterPav_x1150_1550", 1150, 1550)]:
        col = gray[350:1950, xa:xb].mean(axis=1)
        gy = cv2.Sobel(col.reshape(-1, 1), cv2.CV_32F, 0, 1, ksize=5).ravel()
        # Find strong positive (dark->bright) and negative (bright->dark) edges
        print(f"\n  [{name}] key horizontal brightness transitions (y_px, intensity_below, intensity_above, grad):")
        for y in range(10, len(gy) - 10):
            if abs(gy[y]) > 140 and abs(gy[y]) == np.max(np.abs(gy[y-12:y+13])):
                print(f"    y={350+y:4d}  gy={gy[y]:7.1f}  mean_above={col[max(0,y-8)]:5.1f} -> below={col[min(len(col)-1,y+8)]:5.1f}")


def measure_courtyard_ortho():
    """Rectify tour_0w/f_022.jpg and tour_0w/f_024.jpg onto campus (u, v) plane.
    We know Block A East facade line is u = -120.7 (SE=(-121.10, -19.94), NE=(-120.40, +55.91)),
    and Path_1213959847 (Central Avenue center) is at u = -80.76 (span -82.20 to -79.32).
    """
    # Let's inspect tour_0w/f_024.jpg (which shows Block A Center Pavilion + Entrance Landing + N-S Path + Rosebeds!)
    # and tour_0w/f_022.jpg (which shows Entrance Landing + N-S Path + Fountain + Pine Planter + Central Ave!)
    # First save grid_courtyard_f024.png and grid_l93_f001.png so we can read exact pixel correspondences!
    from measure_facades_cv import annotate_grid_crop
    annotate_grid_crop(os.path.join(BASE_DIR, "references/images/tour_0w/f_024.jpg"), 0.0, 0.0, 1.0, 1.0, "Block A Entrance Ortho (tour_0w/f_024)", "grid_courtyard_f024.png")
    annotate_grid_crop(os.path.join(BASE_DIR, "references/images/drone_l93/frame_001.jpg"), 0.0, 0.0, 1.0, 1.0, "Fountain Plaza TopDown (drone_l93/f_001)", "grid_courtyard_l93_f001.png")
    annotate_grid_crop(os.path.join(BASE_DIR, "references/images/tour_0w/f_027.jpg"), 0.0, 0.0, 1.0, 1.0, "FSM South Circle (tour_0w/f_027)", "grid_courtyard_f027.png")
    print("\nWrote courtyard grid images.")


def measure_sfm_block_a():
    """Register sfm_wm8 cameras to campus (u,v,z) using calibrated cameras or known OSM points."""
    # Check what frames in sfm_wm8 overlap with our calibrated cameras or known points
    with open(os.path.join(BASE_DIR, "validation/sfm_wm8/reconstruction.json")) as f:
        wm8 = json.load(f)
    # Wait: let's inspect sfm_wm8/sparse.ply bounding box and check which frames are registered
    pts = np.array(wm8["points3D_xyz"], dtype=np.float64)
    print("\n=== sfm_wm8 stats ===")
    print("pts shape:", pts.shape, "bounds min:", pts.min(axis=0).round(2), "max:", pts.max(axis=0).round(2))
    print("first 15 reg frames:", [fr["name"] for fr in wm8["frames"][:15]])


if __name__ == "__main__":
    measure_block_a_fsm4k_verticals()
    measure_courtyard_ortho()
    measure_sfm_block_a()
