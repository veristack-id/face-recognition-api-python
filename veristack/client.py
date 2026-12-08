"""Veristack face APIs.

    POST /face/compare      are the faces in two images the same person? (1:1)
    POST /face/liveness     live person vs. printed photo, screen or mask
    POST /face/age          is the person clearly over a minimum age?
    /collections/...        enroll faces, then search them (1:N) or verify one person

Every result carries a ``decision``, the ``policy`` that was applied (threshold and
where it came from) and ``warnings``. Thresholds are optional: leave them out to use
the API defaults (0.67 for matching, 0.7 for liveness), or send your own once you
have test data.
"""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .core import Image, VeristackCore, VeristackError


def _seg(value: str) -> str:
    return quote(value, safe="")


class Veristack(VeristackCore):
    # ------------------------------------------------------------- 1:1 match --

    def compare_faces(self, image1: Image, image2: Image, threshold: float | None = None) -> dict[str, Any]:
        """Compare the faces in two images.

        Returns ``{decision: "match" | "no_match" | "no_face", similarity, policy,
        faces_in_image1, faces_in_image2, face1: {box}, face2: {box}, missing, warnings}``.
        """
        return self.multipart("/face/compare", [("image1", image1), ("image2", image2)], {"threshold": threshold})

    def compare_faces_base64(self, base64_1: str, base64_2: str, threshold: float | None = None) -> dict[str, Any]:
        """Same as compare_faces, with base64 strings (plain or data URLs) sent as JSON."""
        body: dict[str, Any] = {"image1": {"image_base64": base64_1}, "image2": {"image_base64": base64_2}}
        if threshold is not None:
            body["threshold"] = threshold
        return self.request("POST", "/face/compare", json=body)

    # -------------------------------------------------------------- liveness --

    def check_liveness(self, image: Image, threshold: float | None = None) -> dict[str, Any]:
        """Selfie liveness.

        Returns ``{decision: "live" | "spoof" | "no_face", score, policy, faces_detected,
        capture_checks: {frontal, occluded, eyes_closed, ...} | None, warnings}``.
        """
        return self.multipart("/face/liveness", [("image", image)], {"threshold": threshold})

    def check_liveness_base64(self, b64: str, threshold: float | None = None) -> dict[str, Any]:
        """Same as check_liveness, with a base64 string sent as JSON."""
        body: dict[str, Any] = {"image": {"image_base64": b64}}
        if threshold is not None:
            body["threshold"] = threshold
        return self.request("POST", "/face/liveness", json=body)

    # ------------------------------------------------------------------- age --

    def estimate_age(
        self, image: Image, minimum_age: int | None = None, threshold: float | None = None
    ) -> dict[str, Any]:
        """Age screening against a minimum age (default 18).

        Returns ``{decision: "pass" | "id_check", minimum_age, estimated_age, confidence,
        faces_detected, warnings}``. The age is estimated from the face: treat it as a
        screening step, never as proof of age.
        """
        return self.multipart("/face/age", [("image", image)], {"minimum_age": minimum_age, "threshold": threshold})

    # --------------------------------------------------- collections (1:N) --
    # A collection stores face templates, never images, and is private to your account.
    # Names are 1 to 48 letters, digits, hyphens or underscores.

    def list_collections(self) -> Any:
        return self.request("GET", "/collections")

    def create_collection(self, name: str) -> dict[str, Any]:
        """Create a collection. Raises VeristackError with code "conflict" (409) if it exists."""
        return self.request("POST", "/collections", json={"name": name})

    def ensure_collection(self, name: str) -> bool:
        """Create the collection unless it already exists. Returns True if it was created."""
        try:
            self.create_collection(name)
            return True
        except VeristackError as e:
            if e.status == 409:
                return False
            raise

    def get_collection(self, name: str) -> dict[str, Any]:
        return self.request("GET", f"/collections/{_seg(name)}")

    def delete_collection(self, name: str) -> None:
        """Delete a collection and every template in it."""
        self.request("DELETE", f"/collections/{_seg(name)}")

    def enroll_face(self, collection: str, subject_id: str, image: Image, replace: bool | None = None) -> dict[str, Any]:
        """Enroll one face under a subject id. The image must show exactly one face.

        Enrolling the same subject again adds another template, unless ``replace`` is True.
        Returns ``{collection, subject_id, template_id, templates_for_subject, warnings}``.
        """
        return self.multipart(
            f"/collections/{_seg(collection)}/subjects",
            [("image", image)],
            {"subject_id": subject_id, "replace": replace},
        )

    def list_subjects(self, collection: str, limit: int | None = None, offset: int | None = None) -> Any:
        return self.request("GET", f"/collections/{_seg(collection)}/subjects", params={"limit": limit, "offset": offset})

    def delete_subject(self, collection: str, subject_id: str) -> None:
        self.request("DELETE", f"/collections/{_seg(collection)}/subjects/{_seg(subject_id)}")

    def search_faces(
        self, collection: str, image: Image, top_k: int | None = None, threshold: float | None = None
    ) -> dict[str, Any]:
        """Search a collection with the largest face in the image (1:N).

        Returns ``{decision, candidates: [{subject_id, similarity, match}], policy,
        faces_in_probe, searched_templates, warnings}``.
        """
        return self.multipart(
            f"/collections/{_seg(collection)}/search", [("image", image)], {"top_k": top_k, "threshold": threshold}
        )

    def verify_face(
        self, collection: str, subject_id: str, image: Image, threshold: float | None = None
    ) -> dict[str, Any]:
        """Face login: compare the image with one enrolled subject (1:1).

        Returns ``{decision, similarity, subject_id, collection, policy, faces_in_probe, warnings}``.
        """
        return self.multipart(
            f"/collections/{_seg(collection)}/subjects/{_seg(subject_id)}/verify",
            [("image", image)],
            {"threshold": threshold},
        )


def capture_issues(checks: dict | None) -> list[str]:
    """Turn a liveness result's capture_checks into readable retake reasons, so you can
    ask for a better selfie instead of rejecting someone. Returns [] when the capture
    looks fine or the API did not report capture checks."""
    if not checks:
        return []
    issues = []
    if checks.get("frontal") is False:
        issues.append("look straight at the camera")
    if checks.get("occluded"):
        issues.append("face partly covered")
    if checks.get("eyes_closed"):
        issues.append("eyes closed")
    if checks.get("mouth_open"):
        issues.append("mouth open")
    if checks.get("small_face"):
        issues.append("move closer")
    if checks.get("quality") == "Low":
        issues.append("low image quality")
    lum = checks.get("luminance")
    if lum and lum != "Normal":
        issues.append(f"{str(lum).lower()} lighting")
    return issues


def file_to_base64(path: str | Path) -> str:
    """Read a file into a base64 string, e.g. for compare_faces_base64()."""
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")
