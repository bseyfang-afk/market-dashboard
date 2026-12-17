"""Build a reviewed two-slide package and authorize export of its exact bytes."""

from dataclasses import dataclass
from datetime import date, datetime
from struct import unpack
from typing import Callable, Optional
from zlib import crc32

from .assessment import Assessment
from .caption import CaptionContext, CaptionMode, CaptionOverflow, assemble_caption
from .composition import Draft, ReviewedFindings, compose
from .package_identity import package_fingerprint


QA_GATES = frozenset({
    "research_integrity", "analytical_consistency", "language_integrity",
    "communication_quality", "regulatory_editorial_compliance",
    "licensing", "publication_integrity",
})
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True)
class RenderInput:
    classifications: tuple[str, ...]
    assessment_date: date
    draft: Draft
    watermark: str


# The renderer returns None only when the required analytical layout does not fit.
# It must render the specified watermark and the protected slide disclaimers.
Renderer = Callable[[RenderInput], Optional[tuple[bytes, bytes]]]


@dataclass(frozen=True)
class Package:
    revision_id: str
    mode: CaptionMode
    slide_one: bytes
    slide_two: bytes
    caption: str

    @property
    def fingerprint(self):
        return package_fingerprint(self.slide_one, self.slide_two, self.caption)


@dataclass(frozen=True)
class BuildResult:
    package: Optional[Package] = None
    blockers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Approval:
    revision_id: str
    fingerprint: str
    reviewer: str
    approved_at: datetime


# Read current verification from the editorial workflow for this assessment revision
# and exact package, including the current licensing decision.
GateCheck = Callable[[str, str], frozenset[str]]


def _check_png(image: bytes):
    """Check PNG framing, chunk integrity, and the required canvas size."""
    if not isinstance(image, bytes) or not image.startswith(PNG_SIGNATURE):
        raise ValueError("invalid_slide_png")
    offset = len(PNG_SIGNATURE)
    has_data = False
    while offset + 12 <= len(image):
        length, kind = unpack(">I4s", image[offset:offset + 8])
        end = offset + 12 + length
        if end > len(image):
            break
        data = image[offset + 8:end - 4]
        if crc32(image[offset + 4:end - 4]) != unpack(">I", image[end - 4:end])[0]:
            break
        if offset == len(PNG_SIGNATURE):
            if kind != b"IHDR" or length != 13:
                break
            if unpack(">II", data[:8]) != (1080, 1350):
                raise ValueError("invalid_slide_dimensions")
        if kind == b"IDAT" and length:
            has_data = True
        if kind == b"IEND" and not length and end == len(image) and has_data:
            return
        offset = end
    raise ValueError("invalid_slide_png")


def build_package(
    assessment: Assessment,
    findings: ReviewedFindings,
    context: CaptionContext,
    revision_id: str,
    max_caption_characters: int,
    render: Renderer,
) -> BuildResult:
    """Select, fit and bind the two slides and caption from one composition."""
    if not revision_id.strip():
        raise ValueError("missing_assessment_revision")
    classifications = tuple(
        getattr(value, "value", value)
        for value in (assessment.environment, assessment.short_term, assessment.medium_term,
                      assessment.trend, assessment.participation, assessment.volatility,
                      assessment.alignment)
    )
    watermark = {
        CaptionMode.HYPOTHETICAL: "HYPOTHETICAL · DRAFT · NOT FOR PUBLICATION",
        CaptionMode.RESEARCHED_DRAFT: "DRAFT · NOT FOR PUBLICATION",
        CaptionMode.PUBLICATION_CANDIDATE: "",
    }.get(context.mode, "")
    accepted = None

    def fits(draft):
        nonlocal accepted
        try:
            caption = assemble_caption(draft, context, max_caption_characters)
        except CaptionOverflow:
            return False
        slides = render(RenderInput(classifications, context.assessment_date, draft, watermark))
        if slides is None:
            return False
        if not isinstance(slides, tuple) or len(slides) != 2:
            raise ValueError("exactly_two_slides_required")
        for slide in slides:
            _check_png(slide)
        accepted = Package(revision_id, context.mode, *slides, caption)
        return True

    result = compose(assessment, findings, fits)
    return BuildResult(accepted, result.blockers)


def _require_release_gates(package: Package, check_gates: GateCheck):
    if package.mode is not CaptionMode.PUBLICATION_CANDIDATE:
        raise ValueError("draft_package_cannot_be_approved_for_publication")
    for slide in (package.slide_one, package.slide_two):
        _check_png(slide)
    missing = QA_GATES - check_gates(package.revision_id, package.fingerprint)
    if missing:
        raise ValueError("unverified_release_gates:" + ",".join(sorted(missing)))


def approve_package(
    package: Package, reviewer: str, approved_at: datetime, check_gates: GateCheck,
) -> Approval:
    """Record an explicit human approval after the seven gates pass."""
    if not reviewer.strip() or approved_at.utcoffset() is None:
        raise ValueError("invalid_human_approval")
    _require_release_gates(package, check_gates)
    return Approval(package.revision_id, package.fingerprint, reviewer, approved_at)


def export_approved(
    package: Package, approval: Approval, current_revision_id: str, check_gates: GateCheck,
) -> tuple[bytes, bytes, bytes]:
    """Return final bytes after rechecking revision, exact payload, and current gates."""
    if (
        not approval.reviewer.strip()
        or approval.approved_at.utcoffset() is None
        or approval.revision_id != package.revision_id
        or current_revision_id != package.revision_id
        or approval.fingerprint != package.fingerprint
    ):
        raise ValueError("approval_does_not_match_current_package")
    _require_release_gates(package, check_gates)
    return package.slide_one, package.slide_two, package.caption.encode("utf-8")
