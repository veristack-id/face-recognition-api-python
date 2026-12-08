"""Face login: is this the enrolled person? Compares a new photo with one subject (1:1).

Usage: python examples/face_login.py [subject_id] [photo.jpg] [--collection examples]
Run examples/enroll.py first.
"""
import argparse

from _common import client, image_arg, run


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("subject", nargs="?", default="person-a")
    ap.add_argument("photo", nargs="?")
    ap.add_argument("--collection", default="examples")
    ap.add_argument("--threshold", type=float)
    args = ap.parse_args()

    vs = client()
    photo = image_arg(args.photo, "person-a-2.jpg")

    res = vs.verify_face(args.collection, args.subject, photo, threshold=args.threshold)
    sim = f"{res['similarity']:.4f}" if isinstance(res.get("similarity"), (int, float)) else "-"
    print(f"{photo.name} vs {args.subject}: {res['decision']} (similarity {sim}, threshold {res['policy']['threshold']})")
    print("Login allowed." if res["decision"] == "match" else "Login refused.")


if __name__ == "__main__":
    run(main)
