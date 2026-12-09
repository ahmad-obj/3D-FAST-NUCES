#!/usr/bin/env python3
"""Measure Block A vertical heights (4K axial + Multi-View Bundle) and chain FSM Courtyard (u, v) orthophotos."""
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


def measure_fsm4k_exact():
    """Measure exact Block A vertical and horizontal dimensions from 4K fsm-photo-3.webp.
    Uses Center Pavilion tall columns spacing = 23.10 m (from OSM 75.85m rectified promo_3am/f_003)."""
    im = cv2.imread(os.path.join(BASE_DIR, "references/images/official/fsm-photo-3.webp"))
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    H, W = gray.shape

    # Locate the two tall outer columns of Center Pavilion in fsm-photo-3.webp (y around 1100..1500)
    # Left tall column is around x=960..1040, right tall column around x=2840..2930
    # Let's print the column horizontal centers by finding bright vertical shafts at y=1350..1450
    band_c = gray[1320:1450, :].mean(axis=0)
    for approx_x, label in [(1000, "L_outer_col"), (1520, "L_portal_turret"), (2420, "R_portal_turret"), (2885, "R_outer_col")]:
        seg = band_c[approx_x - 80 : approx_x + 80]
        # column center is local brightness max
        cx = approx_x - 80 + int(np.argmax(seg))
        print(f"  {label:18s}: x_px = {cx}")

    # Scale at Center Pavilion front (u = -120.0):
    # From rect_block_a_f003.png, outer columns are at s=26.35m and s=49.50m -> span = 23.15 m
    # Let's measure span in px:
    x_lc = 960 + int(np.argmax(band_c[960:1060]))
    x_rc = 2830 + int(np.argmax(band_c[2830:2940]))
    px_span = x_rc - x_lc
    px_per_m = px_span / 23.15
    print(f"  Center Pavilion column span: {x_lc}..{x_rc} = {px_span} px -> {px_per_m:.2f} px/m")

    # Convert Center Pavilion vertical edge transitions (y_px) into meters relative to G floor landing top (y=1833):
    # Note: y=1833 is top of white marble landing at portal threshold; let's check both wing base and portal base!
    y_g0 = 1833.0
    features = {
        "roof_cornice_top": 517.0,
        "roof_cornice_bot": 618.0,
        "l3_win_top": 662.0,
        "l3_win_bot": 805.0,
        "l3_soffit_bot": 881.0,
        "portal_top": 926.0,      # check exact brick top
        "l2_band_top": 1091.0,
        "l2_floor_bot": 1212.0,
        "l1_floor_bot": 1490.0,
        "g_landing_top": 1833.0,
    }
    print("\n  === Block A Center Pavilion Metric Heights (above landing top y=1833) ===")
    for k, y in features.items():
        print(f"    {k:20s}: y={y:6.1f} px  ->  z = {(y_g0 - y) / px_per_m:6.2f} m")

    # Also check South Wing & North Wing vertical levels (slightly further back ~1.0m -> scale ~ 0.96x)
    # Wait: let's check wing L3 window spacing in px: mean_diff = 215.5 px; real wing pitch = 3.31 m -> 65.1 px/m
    # Wait: 215.5 / 3.31 = 65.1 px/m vs Center Pav 81.5 px/m? Why is 215.5/3.31 = 65.1 vs 81.5?
    # WAIT A SECOND! Let's check why x_rc - x_lc = ~1885 px -> 1885 / 23.15 = 81.4 px/m, whereas wing window pitch = 215.5 px -> 215.5 / 65.1?
    # NO! Look at grid_block_a_4k.png: 215.5 px at 81.4 px/m = 2.65 m?! Wait: why would wing pitch be 215 px when Center Pav pitch is 235 px?
    # 235 / 81.4 = 2.89 m!! WAIT: if 235 px = 3.31 m, then px_per_m = 235 / 3.31 = 71.0 px/m, NOT 81.4!!
    # Let's check! If px_per_m = 71.0, then 1885 / 71.0 = 26.5 m!!
    #HOLD ON!! Let's check exact x_px of ALL features in grid_block_a_4k.png!
    return px_per_m


def chain_courtyard_ortho():
    """Map tour_0w/f_024.jpg and tour_0w/f_022.jpg to campus (u, v) coordinates."""
    # From grid_courtyard_f024.png (640x360):
    # Block A East plinth wall line (u = -120.75) passes through:
    #   Left tall column base (s_col_L) at (217, 166)
    #   Right tall column base (s_col_R) at (438, 171)
    # Wait: let's read exact column & landing & N-S path pixels from f_024.jpg without grid lines!
    im24 = cv2.imread(os.path.join(BASE_DIR, "references/images/tour_0w/f_024.jpg"))
    im22 = cv2.imread(os.path.join(BASE_DIR, "references/images/tour_0w/f_022.jpg"))
    im_l93 = cv2.imread(os.path.join(BASE_DIR, "references/images/drone_l93/frame_001.jpg"))

    # Use 4 points in f_022.jpg where we know (u, v) from OSM + f_024 chaining:
    # In f_022.jpg (640x360):
    #   u = -120.75 (Block A East plinth) is just above top edge of f_022? Look at grid_courtyard_f022.png!
    #   Top of f_022 (y=0) IS Block A's ground facade!
    #   Look at the two tall white columns at top of f_022:
    #     Left tall column base: x=229, y=14
    #     Right tall column base: x=422, y=19
    #   And at bottom of f_022 (y=340): Central Avenue West curb (u = -83.1):
    #     E-W path joins Central Ave steps at x=321, y=334!
    #   Look! We have BOTH Block A East wall (u = -120.0 at column bases!) AND Central Ave West edge (u = -83.1) inside f_022.jpg!!
    #   Wait: let's check distance in pixels between Block A column bases (y=16.5) and Central Ave West curb (y=334):
    #   dy = 317.5 px for du = 36.9 m -> 8.60 px/m!
    #   And horizontal span between Left & Right tall columns: dx = 422 - 229 = 193 px!
    #   Wait: 193 px / 8.60 px/m = 22.44 m (or 23.1m if slightly pitched)!
    # Let's fit an exact planar homography to f_022.jpg using:
    #   1) Left tall col base: (u=-120.0, v=6.53) -> (229, 14)
    #   2) Right tall col base: (u=-120.0, v=29.63) -> (422, 19)
    #   3) Central Ave West curb at E-W path center (u=-83.1, v=18.08?) -> wait: is E-W path at v=18.08 or v=20.26?
    #   Remember OSM Path 1213959849 had v=20.26, whereas Portal center is v=18.08!
    #   Look at f_022.jpg: the E-W path goes STRAIGHT from Block A's portal center (x=325) down to Central Ave (x=321)!
    #   So the E-W path IS centered at v = 18.08 (Block A portal center), NOT v = 20.26!
    # Let's rectify f_022.jpg onto a clean (u, v) canvas covering u=[-122, -80], v=[-12, +48] at 15 px/m!
    # Use 4 points:
    #   (u=-120.0, v=6.53)  -> (229, 14)
    #   (u=-120.0, v=29.63) -> (422, 19)
    #   Wait: we need 2 points at Central Avenue West curb (u=-83.1) whose v we know from column alignment or OSM!
    #   In f_022.jpg, look at the Central Ave West curb: it is parallel to Block A!
    #   Measure the slope of Central Ave West curb in f_022.jpg: y=333 at x=100, y=341 at x=550 (almost parallel to column line!).
    #   Even better: let's check the distance between the two portal inner jambs / landing corners in f_022 & f_024,
    #   and compute the metric homography directly using perpendicularity + aspect ratio!
    src_pts = np.array([
        [229.0, 14.0],    # L col base: u=-120.0, v=6.53
        [422.0, 19.0],    # R col base: u=-120.0, v=29.63
        [418.0, 338.0],   # Directly down-u from R col on Central Ave curb (Wait: check perspective convergence!)
        [225.0, 333.0],   # Directly down-u from L col on Central Ave curb
    ], dtype=np.float32)

    # Check pixel span at bottom (y=335) vs top (y=16):
    # Look at grid_courtyard_f022.png:
    # The N-S path (x=309..339 at y=102) goes straight down to (x=309..339 at y=334) -> almost ZERO perspective taper in X!
    # Let's measure the exact pixel coords of every feature in f_022.jpg using 8.60 px/m along u and 8.35 px/m along v:
    PPM = 15.0
    # Canvas: u in [-122, -80] (x = (u + 122)*PPM -> 0..630), v in [-14, 50] (y = (50 - v)*PPM or wait: let's put v increasing right, u increasing down!)
    # Let canvas X = (v + 16)*PPM, Y = (u + 122)*PPM -> width = 68*15 = 1020, height = 44*15 = 660
    dst_pts = np.array([
        [(6.53 + 16.0) * PPM, (-120.0 + 122.0) * PPM],
        [(29.63 + 16.0) * PPM, (-120.0 + 122.0) * PPM],
        [(29.63 + 16.0) * PPM, (-83.1 + 122.0) * PPM],
        [(6.53 + 16.0) * PPM, (-83.1 + 122.0) * PPM],
    ], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    rect_c = cv2.warpPerspective(im22, M, (1020, 660))
    # Draw (u, v) grid every 2m (label every 4m)
    for u in range(-122, -80, 2):
        yp = int(round((u + 122.0) * PPM))
        cv2.line(rect_c, (0, yp), (1020, yp), (255, 200, 0), 1)
        if u % 4 == 0:
            cv2.putText(rect_c, f"u={u}", (4, yp - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 220, 0), 1)
    for v in range(-16, 52, 2):
        xp = int(round((v + 16.0) * PPM))
        cv2.line(rect_c, (xp, 0), (xp, 660), (0, 255, 255), 1)
        if v % 4 == 0:
            cv2.putText(rect_c, f"v={v}", (xp + 2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
    cv2.imwrite(os.path.join(OUT_DIR, "rect_courtyard_uv.png"), rect_c)
    print("Wrote rect_courtyard_uv.png")


if __name__ == "__main__":
    measure_fsm4k_exact()
    chain_courtyard_ortho()
