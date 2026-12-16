"""Phase 5.1 Block C Corrections Reproducible Builder ->
blend/FAST_Islamabad_Phase5_1_BlockC_Corrections.blend (and deliverables/ mirror).

Preserves the Phase 5 checkpoint (`blend/FAST_Islamabad_Phase5_BlockC_Fidelity.blend`)
and rebuilds only the corrected Phase 5.1 model cleanly from current parameterized scripts.
"""
import argparse
import os
import shutil
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from core.gis_loader import BASE_DIR
from build_phase5 import build_phase5_geometry


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out",
        default=os.path.join(BASE_DIR, "blend", "FAST_Islamabad_Phase5_1_BlockC_Corrections.blend"),
    )
    ap.add_argument("--no-deliverable-copy", action="store_true")
    args = ap.parse_args(argv)

    build_phase5_geometry(out_blend=args.out)
    if not args.no_deliverable_copy:
        deliv = os.path.join(BASE_DIR, "deliverables", os.path.basename(args.out))
        os.makedirs(os.path.dirname(deliv), exist_ok=True)
        shutil.copy2(args.out, deliv)
        print("Mirrored deliverable:", deliv)


if __name__ == "__main__":
    main()
