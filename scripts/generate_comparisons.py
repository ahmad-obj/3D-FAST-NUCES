"""Phase 6: Generate side-by-side Reference vs 3D Reconstruction comparison plates."""
import os
from PIL import Image, ImageDraw

BASE_DIR = "/home/mmm/maps-to-whatsapp-message/fast_islamabad_3d"

PAIRS = [
    (
        "Aerial NW Overview: Drone Ref (2024) vs 3D Twin (2026 State)",
        "references/images/drone_wm8/frame_001.jpg",
        "renders/final/02_aerial_nw_hero.png",
        "renders/validation/compare_aerial_nw.png",
    ),
    (
        "Block A (FSM) Front & Fountain: Official Photo vs 3D Twin",
        "references/images/official/fsm-photo-3.webp",
        "renders/final/04_block_a_fsm_front.png",
        "renders/validation/compare_block_a.png",
    ),
    (
        "Block B (FSE) Courtyard & Helical Stair: Official Photo vs 3D Twin",
        "references/images/official/fse-photo-2.webp",
        "renders/final/05_block_b_fse_courtyard.png",
        "renders/validation/compare_block_b.png",
    ),
    (
        "Block C & Block D (2025) + Skybridges: Official Photo vs 3D Twin",
        "references/images/official/campus-1.webp",
        "renders/final/10_match_block_cd_ne.png",
        "renders/validation/compare_block_cd.png",
    ),
    (
        "Relocated Mosque & Basketball/Tennis Courts: 2026 Video vs 3D Twin",
        "references/images/tour_wk_end/e_022.jpg",
        "renders/final/07_mosque_and_sports_courts.png",
        "renders/validation/compare_mosque_courts.png",
    ),
]


def make_comparisons():
    os.makedirs(os.path.join(BASE_DIR, "renders", "validation"), exist_ok=True)
    for title, ref_rel, ren_rel, out_rel in PAIRS:
        ref_p = os.path.join(BASE_DIR, ref_rel)
        ren_p = os.path.join(BASE_DIR, ren_rel)
        if not (os.path.exists(ref_p) and os.path.exists(ren_p)):
            print("Skip missing:", ref_p, ren_p)
            continue
        im_ref = Image.open(ref_p).convert("RGB")
        im_ren = Image.open(ren_p).convert("RGB")
        target_h = 520
        im_ref = im_ref.resize((int(im_ref.width * target_h / im_ref.height), target_h), Image.Resampling.LANCZOS)
        im_ren = im_ren.resize((int(im_ren.width * target_h / im_ren.height), target_h), Image.Resampling.LANCZOS)
        pad = 24
        header = 44
        W = im_ref.width + im_ren.width + pad * 3
        H = target_h + header + pad * 2
        canvas = Image.new("RGB", (W, H), (24, 26, 30))
        draw = ImageDraw.Draw(canvas)
        draw.text((pad, 14), title, fill=(240, 240, 240))
        draw.text((pad, header + target_h + 6), "REFERENCE EVIDENCE", fill=(180, 220, 255))
        draw.text((im_ref.width + pad * 2, header + target_h + 6), "3D RECONSTRUCTION (CYCLES)", fill=(180, 255, 190))
        canvas.paste(im_ref, (pad, header))
        canvas.paste(im_ren, (im_ref.width + pad * 2, header))
        out_p = os.path.join(BASE_DIR, out_rel)
        canvas.save(out_p)
        print("Saved comparison:", out_p)


if __name__ == "__main__":
    make_comparisons()
