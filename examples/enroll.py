"""Enroll faces for 1:N search: extract a template for each face and store it
in out/gallery.json. Templates are reusable: search later without re-uploading images.

Usage: python examples/enroll.py [image ...]            (default: all person-*.jpg samples)
       python examples/enroll.py --name alice a.jpg     (label the entries)
Cost: one /face/templates call per image.
"""
import argparse
import json
from datetime import datetime, timezone

from _common import OUT, SAMPLES_DIR, client, image_arg, run

GALLERY = OUT / "gallery.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
    ap.add_argument("images", nargs="*")
    args = ap.parse_args()

    vs = client()
    files = [image_arg(p) for p in args.images] or sorted(SAMPLES_DIR.glob("person-*.jpg"))
    gallery = json.loads(GALLERY.read_text()) if GALLERY.exists() else []

    for file in files:
        faces = vs.face_templates(file).get("faces", [])
        for i, f in enumerate(faces):
            gallery.append({
                "id": f"{file.name}#{i}",
                "name": args.name or file.stem,
                "source": file.name,
                "box": [f["x1"], f["y1"], f["x2"], f["y2"]],
                "template": f["template"],
                "enrolled_at": datetime.now(timezone.utc).isoformat(),
            })
        print(f"{file.name}: {len(faces)} face(s) enrolled")

    OUT.mkdir(exist_ok=True)
    GALLERY.write_text(json.dumps(gallery, indent=2))
    print(f"\nGallery now has {len(gallery)} face(s) -> {GALLERY}")
    print("Next: python examples/search.py <probe.jpg>")


if __name__ == "__main__":
    run(main)
