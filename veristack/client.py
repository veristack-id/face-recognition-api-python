"""Veristack face APIs.

    POST /face/compare    1:1 similarity between every face in two images
    POST /face/templates  reusable face template for every face in an image
    POST /face/match      compare one template with many (1:N search)
    POST /liveness/check  live person vs. photo / screen / mask
"""
from __future__ import annotations

from typing import Any

from .core import Image, VeristackCore

# Starting thresholds from the Veristack docs. Tune them for your risk level.
THRESHOLDS = {"similarity": 0.67, "liveness": 0.7}


class Veristack(VeristackCore):
    def compare_faces(self, image1: Image, image2: Image) -> dict[str, Any]:
        """Compare every face in image1 with every face in image2.

        Returns ``{resultCode, faces1[], faces2[], results: [{face1, face2, similarity}]}``.
        """
        return self.multipart("/face/compare", [("file1", image1), ("file2", image2)])

    def compare_faces_base64(self, base64_1: str, base64_2: str) -> dict[str, Any]:
        """Same as compare_faces, with base64 strings sent as JSON."""
        return self.request("POST", "/face/compare", json={"base64_1": base64_1, "base64_2": base64_2})

    def face_templates(self, image: Image) -> dict[str, Any]:
        """Returns ``{resultCode, faces: [{x1, y1, x2, y2, yaw, ..., template}]}``."""
        return self.multipart("/face/templates", [("file", image)])

    def match_faces(self, probe: str, gallery: list[str]) -> dict[str, Any]:
        """Returns ``{resultCode, similarities: [float]}`` in gallery order."""
        return self.request("POST", "/face/match", json={"probe": probe, "gallery": gallery})

    def check_liveness(self, image: Image) -> dict[str, Any]:
        """Returns ``{face_state: {...}, faces: [{liveness, x1, y1, ...}]}``."""
        return self.multipart("/liveness/check", [("file", image)])

    def check_liveness_base64(self, base64: str) -> dict[str, Any]:
        """Same as check_liveness, with a base64 string."""
        return self.request("POST", "/liveness/check", json={"base64": base64})


def face_issues(f: dict) -> list[str]:
    """Turn a face's pose and quality values into readable capture problems,
    so you can ask for a retake before trusting a score. Limits are demo defaults."""
    issues = []
    if abs(f.get("yaw", 0)) > 30 or abs(f.get("pitch", 0)) > 25:
        issues.append("head turned")
    if f.get("face_quality", 1) < 0.5:
        issues.append("low quality")
    lum = f.get("face_luminance")
    if lum is not None and (lum < 50 or lum > 220):
        issues.append("bad lighting")
    if f.get("face_occlusion", 0) > 0.5:
        issues.append("face covered")
    if f.get("left_eye_closed", 0) > 0.5 and f.get("right_eye_closed", 0) > 0.5:
        issues.append("eyes closed")
    if f.get("eye_dist", 100) < 30:
        issues.append("face too small")
    return issues
