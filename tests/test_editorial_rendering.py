"""Exercise the real Pillow renderer through the package builder."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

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
            self.assertNotIn("ChartMill", package.caption)
            for slide in (package.slide_one, package.slide_two):
                with Image.open(BytesIO(slide)) as image:
                    self.assertEqual(image.size, (1080, 1350))
                    image.load()
            with self.assertRaisesRegex(ValueError, "draft_package"):
                approve_package(package, "editor", NOW, pass_gates)
