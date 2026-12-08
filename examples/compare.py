"""1:1 face matching: are the faces in two images the same person?

Usage: python examples/compare.py [reference.jpg] [candidate.jpg] [--threshold 0.67]
"""
import argparse

from _common import client, image_arg, run, show


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("reference", nargs="?")
    ap.add_argument("candidate", nargs="?")
    ap.add_argument("--threshold", type=float)
    args = ap.parse_args()

    vs = client()
    a = image_arg(args.reference, "person-a-1.jpg")
    b = image_arg(args.candidate, "person-a-2.jpg")

    res = vs.compare_faces(a, b, threshold=args.threshold)
    show("POST /face/compare", res)

    print(f"\nFaces found: {res['faces_in_image1']} in image 1, {res['faces_in_image2']} in image 2")
    if res["decision"] == "no_face":
        missing = " and ".join(res.get("missing") or []) or "one of the images"
        print(f"No face in {missing}. Ask for a clearer photo.")
        return
    verdict = "SAME PERSON" if res["decision"] == "match" else "DIFFERENT PEOPLE"
    p = res["policy"]
    print(f"{verdict}: similarity {res['similarity']:.4f} (threshold {p['threshold']}, {p['source']})")
    for w in res.get("warnings", []):
        print(f"  ! {w}")


if __name__ == "__main__":
    run(main)
