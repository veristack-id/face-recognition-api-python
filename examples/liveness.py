"""Face liveness: is this a real, present person, or a photo, screen or mask?

Usage: python examples/liveness.py [selfie.jpg ...] [--threshold 0.7]
       (default: every liveness-*.jpg sample)
"""
import argparse

from _common import SAMPLES_DIR, client, image_arg, run, show
from veristack import capture_issues

LABEL = {"live": "LIVE   ", "spoof": "SPOOF  ", "no_face": "NO FACE"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("images", nargs="*")
    ap.add_argument("--threshold", type=float)
    args = ap.parse_args()

    vs = client()
    files = [image_arg(p) for p in args.images] or sorted(SAMPLES_DIR.glob("liveness-*.jpg"))

    for file in files:
        res = vs.check_liveness(file, threshold=args.threshold)
        if len(files) == 1:
            show("POST /face/liveness", res)
        score = f"{res['score']:.3f}" if isinstance(res.get("score"), (int, float)) else "  -  "
        retake = capture_issues(res.get("capture_checks"))
        hint = f"retake? {', '.join(retake)}" if retake else ""
        print(f"{LABEL.get(res['decision'], res['decision'])} {score}  {file.name:<26} {hint}")


if __name__ == "__main__":
    run(main)
