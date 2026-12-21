"""Exercise the real Pillow renderer through the package builder."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from editorial_engine.export import approve_package
from editorial_engine.rendering import BrandedRenderer
from test_editorial_export import NOW, build, pass_gates


class EditorialRenderingTests(unittest.TestCase):
    def test_render_hypothetical_package_and_reject_overflow(self):
        with TemporaryDirectory() as directory:
            background = Path(directory) / "background.png"
            logo = Path(directory) / "logo.png"
            Image.new("RGB", (1080, 1350), "#071D40").save(background)
            Image.new("RGBA", (82, 60), (255, 255, 255, 255)).save(logo)
            renderer = BrandedRenderer(background, logo, "DejaVuSans.ttf", "DejaVuSans-Bold.ttf")

            def render(request):
                oversized = replace(request.draft.slide[0], text="Long text " * 500)
                overflowing = replace(request.draft, slide=(oversized, *request.draft.slide[1:]))
                self.assertIsNone(renderer(replace(request, draft=overflowing)))
                self.assertIn("HYPOTHETICAL", request.watermark)
                return renderer(request)

            package = build(render=render).package
            self.assertIsNotNone(package)
            self.assertEqual(package, build(render=renderer).package)
            text_draw = ImageDraw.ImageDraw.text

            def check_counters(renderer, expected):
                counters = []

                def capture(draw, position, text, *args, **kwargs):
                    if position == (1016, 231):
                        counters.append(text)
                    return text_draw(draw, position, text, *args, **kwargs)

                with patch.object(ImageDraw.ImageDraw, "text", capture):
                    self.assertIsNotNone(build(render=renderer).package)
                self.assertEqual(counters[-2:], expected)

            check_counters(renderer, ["01 / 02", "02 / 02"])
            three_slide = BrandedRenderer(
                background, logo, "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", carousel_total=3,
            )
            check_counters(three_slide, ["01 / 03", "02 / 03"])
            self.assertNotIn("ChartMill", package.caption)
            for slide in (package.slide_one, package.slide_two):
                with Image.open(BytesIO(slide)) as image:
                    self.assertEqual(image.size, (1080, 1350))
                    image.load()
            with self.assertRaisesRegex(ValueError, "draft_package"):
                approve_package(package, "editor", NOW, pass_gates)
