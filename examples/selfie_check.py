"""Selfie check: the usual onboarding pair.
  1. /liveness/check  the selfie shows a live person
  2. /face/compare    the selfie matches a reference photo (e.g. an ID portrait)
Liveness runs first, so you don't pay for a comparison when the selfie is a spoof.

Usage: python examples/selfie_check.py [selfie.jpg] [reference.jpg]
"""
import sys

from _common import client, image_arg, run
from veristack import THRESHOLDS, face_issues


def decide(decision: str, why: str) -> None:
    print(f"\nDecision: {decision}. {why}")


def main():
    vs = client()
    selfie = image_arg(sys.argv[1] if len(sys.argv) > 1 else None, "person-a-2.jpg")
    reference = image_arg(sys.argv[2] if len(sys.argv) > 2 else None, "person-a-1.jpg")

    faces = vs.check_liveness(selfie).get("faces") or []
    if not faces:
        return decide("REJECT", "No face in the selfie.")
    face = faces[0]
    issues = face_issues(face)
    print(f"Liveness: {face['liveness']:.3f}" + (f"  (capture: {', '.join(issues)})" if issues else ""))
    if face["liveness"] < THRESHOLDS["liveness"]:
        return decide("RETAKE" if issues else "REJECT", "Selfie did not pass liveness.")

    results = vs.compare_faces(reference, selfie)["results"]
    if not results:
        return decide("REVIEW", "No face found in the reference image.")
    best = max(r["similarity"] for r in results)
    print(f"Similarity to reference: {best:.4f}")
    if best < THRESHOLDS["similarity"]:
        return decide("REJECT", "Selfie does not match the reference.")
    decide("APPROVE", "Live selfie that matches the reference.")


if __name__ == "__main__":
    run(main)
