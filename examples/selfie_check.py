"""Selfie check: the usual onboarding pair.

  1. /face/liveness  the selfie shows a live person
  2. /face/compare   the selfie matches a reference photo (e.g. the photo on an ID)

Liveness runs first, so you don't pay for a comparison when the selfie is a spoof.
To read the ID and run both checks in one call, see POST /verify in the
id-document-verification examples.

Usage: python examples/selfie_check.py [selfie.jpg] [reference.jpg]
"""
import sys

from _common import client, image_arg, run
from veristack import capture_issues


def decide(decision: str, why: str) -> None:
    print(f"\nDecision: {decision}. {why}")


def main():
    vs = client()
    selfie = image_arg(sys.argv[1] if len(sys.argv) > 1 else None, "person-a-2.jpg")
    reference = image_arg(sys.argv[2] if len(sys.argv) > 2 else None, "person-a-1.jpg")

    live = vs.check_liveness(selfie)
    retake = capture_issues(live.get("capture_checks"))
    score = f" (score {live['score']:.3f})" if isinstance(live.get("score"), (int, float)) else ""
    print(f"Liveness: {live['decision']}{score}")
    if live["decision"] == "no_face":
        return decide("RETAKE", "No face in the selfie.")
    if live["decision"] != "live":
        if retake:
            return decide("RETAKE", f"Poor capture: {', '.join(retake)}.")
        return decide("REJECT", "The selfie did not pass liveness.")

    cmp = vs.compare_faces(reference, selfie)
    sim = f" (similarity {cmp['similarity']:.4f})" if isinstance(cmp.get("similarity"), (int, float)) else ""
    print(f"Match:    {cmp['decision']}{sim}")
    if cmp["decision"] == "no_face":
        missing = " and ".join(cmp.get("missing") or []) or "one of the images"
        return decide("REVIEW", f"No face found in {missing}.")
    if cmp["decision"] != "match":
        return decide("REJECT", "The selfie does not match the reference.")
    decide("APPROVE", "A live selfie that matches the reference.")


if __name__ == "__main__":
    run(main)
