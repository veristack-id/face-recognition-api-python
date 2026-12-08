"""1:N face search: who in the collection is this? Uses the largest face in the photo.

Usage: python examples/search.py [probe.jpg] [--collection examples] [--top 5] [--threshold 0.67]
Run examples/enroll.py first.
"""
import argparse

from _common import client, image_arg, run, show


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("probe", nargs="?")
    ap.add_argument("--collection", default="examples")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--threshold", type=float)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    vs = client()
    probe = image_arg(args.probe, "person-a-2.jpg")

    res = vs.search_faces(args.collection, probe, top_k=args.top, threshold=args.threshold)
    if args.json:
        show(f"POST /collections/{args.collection}/search", res)

    if res["decision"] == "no_face":
        print(f"No face found in {probe.name}.")
        return
    print(f'\n{probe.name} against {res["searched_templates"]} template(s) in "{args.collection}" '
          f'(threshold {res["policy"]["threshold"]}):')
    if not res["candidates"]:
        print("  no candidates")
    for c in res["candidates"]:
        print(f"  {'MATCH' if c['match'] else '     '}  {c['similarity']:.4f}  {c['subject_id']}")
    print(f"\nDecision: {res['decision']}")


if __name__ == "__main__":
    run(main)
