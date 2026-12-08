"""Face liveness: is this a real, present person, or a photo / screen / mask?

Usage: python examples/liveness.py [selfie.jpg ...]     (default: all liveness-*.jpg samples)
"""
import sys

from _common import SAMPLES_DIR, client, image_arg, run, show
from veristack import THRESHOLDS


def main():
    vs = client()
    files = [image_arg(p) for p in sys.argv[1:]] or sorted(SAMPLES_DIR.glob("liveness-*.jpg"))

    for file in files:
        res = vs.check_liveness(file)
        if len(files) == 1:
            show("POST /liveness/check", res)

        s = res.get("face_state") or {}
        capture = [
            label
            for label, bad in (
                ("not frontal", s.get("is_not_front")),
                ("occluded", s.get("is_occluded")),
                ("too small", s.get("is_small")),
                ("at image edge", s.get("is_boundary_face")),
                ("eyes closed", s.get("eye_closed")),
                ("low quality", s.get("quality") == "Low"),
                (str(s.get("luminance", "")).lower(), s.get("luminance") not in (None, "Normal")),
            )
            if bad
        ]
        faces = res.get("faces") or []
        if not faces:
            verdict, score = "NO FACE ", "  -  "
        else:
            live = faces[0]["liveness"]
            verdict = "LIVE    " if live >= THRESHOLDS["liveness"] else "SPOOF   "
            score = f"{live:.3f}"
        note = f"retake? {', '.join(capture)}" if capture else ""
        print(f"{verdict} {score}  {file.name:<26} {note}")


if __name__ == "__main__":
    run(main)
