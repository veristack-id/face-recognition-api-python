"""1:1 face matching: are the faces in two images the same person?

Usage: python examples/compare.py [reference.jpg] [candidate.jpg]
"""
import sys

from _common import client, image_arg, run, show
from veristack import THRESHOLDS, face_issues


def main():
    vs = client()
    a = image_arg(sys.argv[1] if len(sys.argv) > 1 else None, "person-a-1.jpg")
    b = image_arg(sys.argv[2] if len(sys.argv) > 2 else None, "person-a-2.jpg")

    res = vs.compare_faces(a, b)
    show("POST /face/compare", res)

    print(f"\nFaces found: {len(res['faces1'])} in image 1, {len(res['faces2'])} in image 2")
    for label, faces in (("image 1", res["faces1"]), ("image 2", res["faces2"])):
        for i, f in enumerate(faces):
            if issues := face_issues(f):
                print(f"  ! {label} face {i}: {', '.join(issues)}")

    if not res["results"]:
        print("No face pair to compare.")
        return
    print("\nPairs:")
    for r in sorted(res["results"], key=lambda r: -r["similarity"]):
        same = "SAME" if r["similarity"] >= THRESHOLDS["similarity"] else "different"
        print(f"  face1[{r['face1']}] <-> face2[{r['face2']}]  {r['similarity']:.4f}  {same}")


if __name__ == "__main__":
    run(main)
