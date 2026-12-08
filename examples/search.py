"""1:N face search: find the probe's face in the gallery built by enroll.py.

Usage: python examples/search.py [probe.jpg] [--top 5]
Cost: one /face/templates call (probe) + one /face/match call.
"""
import argparse
import json
import sys

from _common import OUT, client, image_arg, run
from veristack import THRESHOLDS

GALLERY = OUT / "gallery.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("probe", nargs="?")
    ap.add_argument("--top", type=int, default=5)
    args = ap.parse_args()

    if not GALLERY.exists():
        sys.exit("No gallery yet. Run: python examples/enroll.py")
    gallery = json.loads(GALLERY.read_text())
    vs = client()
    probe_file = image_arg(args.probe, "person-a-1.jpg")

    probe = vs.face_templates(probe_file)
    if not probe.get("faces"):
        raise SystemExit(f"No face found in {probe_file}")
    if len(probe["faces"]) > 1:
        print(f"({len(probe['faces'])} faces in probe, using the first)")

    sims = vs.match_faces(probe["faces"][0]["template"], [g["template"] for g in gallery])["similarities"]
    ranked = sorted(zip(gallery, sims), key=lambda x: -x[1])[: args.top]

    print(f"\nTop {len(ranked)} matches for {probe_file.name} (threshold {THRESHOLDS['similarity']}):")
    for g, s in ranked:
        hit = "MATCH" if s >= THRESHOLDS["similarity"] else "     "
        print(f"  {hit}  {s:.4f}  {g['name']:<28} {g['id']}")


if __name__ == "__main__":
    run(main)
