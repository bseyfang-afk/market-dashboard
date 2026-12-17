"""Exercise package assembly and release gates with in-memory PNG fixtures."""

from dataclasses import replace
from datetime import date, datetime, timezone
from struct import pack
import unittest
from zlib import compress, crc32

from editorial_engine.caption import CaptionContext, CaptionMode, ReviewedSource
from editorial_engine.export import (
    PNG_SIGNATURE, QA_GATES, approve_package, build_package, export_approved,
)
from test_editorial_composition import ASSESSMENT, FINDINGS


def chunk(kind, data):
    return pack(">I", len(data)) + kind + data + pack(">I", crc32(kind + data))


def png(value, width=1080, height=1350):
    return PNG_SIGNATURE + b"".join((
        chunk(b"IHDR", pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)),
        chunk(b"IDAT", compress((b"\0" + bytes([value]) * width) * height)),
        chunk(b"IEND", b""),
    ))


SLIDES = png(1), png(2)
NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)
HYPOTHETICAL = CaptionContext(date(2026, 12, 17))
CANDIDATE = replace(HYPOTHETICAL, mode=CaptionMode.PUBLICATION_CANDIDATE,
                    sources=(ReviewedSource("ChartMill", "fixture-only", True),))


def pass_gates(*_):
    return QA_GATES


def build(context=HYPOTHETICAL, render=lambda _: SLIDES, limit=2000):
    return build_package(ASSESSMENT, FINDINGS, context, "revision-1", limit, render)


class EditorialExportTests(unittest.TestCase):
    def test_composed_draft_uses_renderer_fit_and_public_fields(self):
        seen = []

        def render(request):
            seen.append(request)
            self.assertEqual(len(request.classifications), 7)
            self.assertNotIn("EC02", request.classifications)
            return SLIDES if request.draft.body_px == 33 else None

        package = build(render=render).package
        self.assertEqual(seen[-1].draft.body_px, 33)
        self.assertIn("HYPOTHETICAL", seen[-1].watermark)
        self.assertNotIn("ChartMill", package.caption)
        self.assertEqual((package.slide_one, package.slide_two), SLIDES)
        with self.assertRaisesRegex(ValueError, "draft_package"):
            approve_package(package, "editor", NOW, pass_gates)

    def test_overflow_and_bad_png_block_package(self):
        for result in (build(limit=100), build(render=lambda _: None)):
            self.assertEqual(result.blockers, ("approved_wording_does_not_fit",))
            self.assertIsNone(result.package)
        for invalid, error in (
            ((SLIDES[0],), "exactly_two_slides"),
            ((SLIDES[0], png(2, 10)), "invalid_slide_dimensions"),
            ((SLIDES[0], SLIDES[1][:-3]), "invalid_slide_png"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                build(render=lambda _: invalid)

    def test_approval_and_export_recheck_exact_bytes_and_licensing(self):
        package = build(CANDIDATE).package
        checked = []

        def gates(revision, fingerprint):
            checked.append((revision, fingerprint))
            return QA_GATES

        approval = approve_package(package, "editor", NOW, gates)
        self.assertEqual(export_approved(package, approval, "revision-1", gates),
                         (*SLIDES, package.caption.encode()))
        self.assertEqual(checked, [(package.revision_id, package.fingerprint)] * 2)
        for changed, revision in (
            (replace(package, caption=package.caption + "\n"), "revision-1"),
            (replace(package, slide_two=SLIDES[0]), "revision-1"),
            (package, "revision-2"),
        ):
            with self.assertRaisesRegex(ValueError, "approval_does_not_match"):
                export_approved(changed, approval, revision, gates)
        with self.assertRaisesRegex(ValueError, "unverified_release_gates:licensing"):
            export_approved(package, approval, "revision-1",
                            lambda *_: QA_GATES - {"licensing"})
