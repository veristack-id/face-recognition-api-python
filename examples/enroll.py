"""Enroll faces into a collection for 1:N search and face login.

The collection stores face templates, never the images, and is private to your account.

Usage: python examples/enroll.py [image ...] [--collection examples] [--subject user-1042] [--replace]
  With no images, enrolls person-a-1.jpg, person-b.jpg and person-c.jpg as
  person-a, person-b and person-c (person-a-2.jpg is kept back as a search probe).
  Without --subject, the subject id comes from the file name.
Cost: one enrollment per image.
"""
import argparse
import re

from _common import client, image_arg, run
from veristack import VeristackError


def subject_from_file(path) -> str:
    """person-a-1.jpg -> person-a. Use your own user ids, never names or emails."""
    return re.sub(r"-\d+$", "", path.stem)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("images", nargs="*")
    ap.add_argument("--collection", default="examples")
    ap.add_argument("--subject")
    ap.add_argument("--replace", action="store_true")
    args = ap.parse_args()

    vs = client()
    files = [image_arg(p) for p in (args.images or ["person-a-1.jpg", "person-b.jpg", "person-c.jpg"])]
    name = args.collection

    if vs.ensure_collection(name):
        print(f'Created collection "{name}"')

    for file in files:
        subject = args.subject or subject_from_file(file)
        try:
            res = vs.enroll_face(name, subject, file, replace=args.replace or None)
            print(f"OK    {file.name:<22} -> {res['subject_id']} ({res['templates_for_subject']} template(s))")
        except VeristackError as e:
            # 422 no_face: enrollment needs exactly one clear face in the image.
            print(f"FAIL  {file.name:<22} {e.code or e.status}: {e}")
    print(f"\nNext: python examples/search.py person-a-2.jpg --collection {name}")


if __name__ == "__main__":
    run(main)
