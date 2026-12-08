"""Age screening: is the person in the selfie clearly over a minimum age?

"pass" means clearly above the minimum; "id_check" means ask for an ID document.
The age is estimated from the face: a screening step, never proof of age.

Usage: python examples/age.py [selfie.jpg ...] [--minimum-age 18]
"""
import argparse

from _common import client, image_arg, run, show


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("images", nargs="*")
    ap.add_argument("--minimum-age", type=int, default=18)
    args = ap.parse_args()

    vs = client()
    files = [image_arg(p) for p in args.images] or [image_arg(None, "person-b.jpg")]

    for file in files:
        res = vs.estimate_age(file, minimum_age=args.minimum_age)
        if len(files) == 1:
            show("POST /face/age", res)
        age = res.get("estimated_age") or "?"
        verdict = f"PASS     clearly {args.minimum_age}+" if res["decision"] == "pass" else "ID CHECK ask for a document"
        print(f"{verdict}  (estimated age {age})  {file.name}")


if __name__ == "__main__":
    run(main)
