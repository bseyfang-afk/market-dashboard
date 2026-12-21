"""Pillow renderer for the approved Arctic.Signals two-slide layout."""

from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .composition import SECTION_ORDER
from .export import RenderInput


SIZE = (1080, 1350)
WHITE, MUTED, CYAN, AMBER = "#F1F5F9", "#C5D5E7", "#22DFF5", "#FBBF24"
COMPACT_DISCLAIMER = "For informational purposes only. Not investment or trading advice."
EXTENDED_DISCLAIMER = (
    "For informational and educational purposes only. Independent market analysis — "
    "not investment or trading advice, nor a recommendation to buy, sell or hold any financial instrument."
)
CLASSIFICATIONS = (
    ("Overall market environment", {
        "ME01": ("Broad strength", "#4ADE80"), "ME02": ("Moderate strength", "#86CDA5"),
        "ME03": ("Mixed conditions", "#94A3B8"), "ME04": ("Moderate weakness", "#E5A85D"),
        "ME05": ("Broad weakness", "#F87171"),
    }),
    ("Short-term direction", {
        "Positive": ("Positive", "#4ADE80"), "Neutral": ("Neutral", "#94A3B8"),
        "Negative": ("Negative", "#F87171"),
    }),
    ("Medium-term direction", {
        "Positive": ("Positive", "#4ADE80"), "Neutral": ("Neutral", "#94A3B8"),
        "Negative": ("Negative", "#F87171"),
    }),
    ("Trend development", {
        "TD01": ("Improving", "#4ADE80"), "TD02": ("Stable", "#94A3B8"),
        "TD03": ("Deteriorating", "#F87171"),
    }),
    ("Market participation", {
        "MP01": ("Broad strength", "#4ADE80"), "MP02": ("Mixed", "#94A3B8"),
        "MP03": ("Broad weakness", "#F87171"),
    }),
    ("Volatility environment", {
        "VE01": ("Calm", "#94A3B8"), "VE02": ("Elevated", AMBER), "VE03": ("Stressed", "#F87171"),
    }),
    ("Regional alignment", {
        "RA01": ("Aligned", "#22A0F5"), "RA02": ("Divergent", AMBER), "RA03": ("Unclear", "#94A3B8"),
    }),
)
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def _wrap(draw, text, face, width):
    lines = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}" if current else word
        if current and draw.textlength(trial, font=face) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    if any(draw.textlength(line, font=face) > width for line in lines):
        return None
    return lines


def _panel(draw, box):
    draw.rounded_rectangle(box, radius=24, fill="#0B1C32", outline="#315777", width=2)


def _png(canvas):
    buffer = BytesIO()
    canvas.convert("RGB").save(buffer, format="PNG")
    return buffer.getvalue()


class BrandedRenderer:
    """Render with caller-supplied approved artwork, transparent logo and Inter fonts."""

    def __init__(self, background, logo, regular_font, bold_font, *, carousel_total=2):
        if type(carousel_total) is not int or carousel_total not in (2, 3):
            raise ValueError("invalid_editorial_carousel_total")
        self.carousel_total = carousel_total
        with Image.open(background) as source:
            artwork = ImageOps.fit(source.convert("RGBA"), SIZE, Image.Resampling.LANCZOS)
        tint = Image.new("RGBA", SIZE, (5, 13, 28, 110))
        self.background = Image.alpha_composite(artwork, tint)
        with Image.open(logo) as source:
            mark = source.convert("RGBA")
        self.logo = mark.crop(mark.getchannel("A").getbbox())
        self.logo.thumbnail((82, 60), Image.Resampling.LANCZOS)
        self.font = lru_cache(maxsize=32)(
            lambda size, bold=False: ImageFont.truetype(str(bold_font if bold else regular_font), size)
        )

    def _base(self, request, number, title, disclaimer):
        canvas = self.background.copy()
        canvas.alpha_composite(self.logo, (64, 51))
        draw = ImageDraw.Draw(canvas)
        draw.text((164, 62), "Arctic.Signals", font=self.font(34, True), fill=WHITE, anchor="lt")
        draw.text((64, 144), title, font=self.font(64, True), fill=WHITE, anchor="lt")
        day = request.assessment_date
        scope = f"US AND EUROPEAN EQUITIES  •  {day.day} {MONTHS[day.month-1]} {day.year}"
        draw.text((64, 231), scope, font=self.font(24), fill=MUTED, anchor="lt")
        draw.text((1016, 231), f"{number:02d} / {self.carousel_total:02d}", font=self.font(24, True), fill=CYAN, anchor="rt")
        draw.line((64, 274, 1016, 274), fill="#346787", width=2)
        _panel(draw, (64, 1110, 1016, 1263))
        disclaimer_font = self.font(27)
        lines = _wrap(draw, disclaimer, disclaimer_font, 900)
        if not lines or len(lines) > 3:
            raise ValueError("protected_disclaimer_does_not_fit")
        for index, line in enumerate(lines):
            draw.text((90, 1132 + index * 34), line, font=disclaimer_font, fill=MUTED, anchor="lt")
        draw.text((64, 1292), "Less noise. More signal.", font=self.font(23, True), fill=WHITE, anchor="lt")
        if request.watermark:
            draw.text((1016, 1292), request.watermark, font=self.font(21, True), fill=AMBER, anchor="rt")
        return canvas, draw

    def _analysis_layout(self, draft):
        draw = ImageDraw.Draw(self.background)
        face = self.font(draft.body_px)
        advance = draft.body_px + 8
        y = 303
        layout = []
        for section in SECTION_ORDER:
            blocks = [_wrap(draw, e.text, face, 894) for e in draft.slide if e.section == section]
            if not blocks or any(not block for block in blocks):
                return None
            height = 81 + sum(len(block) * advance for block in blocks) + 10 * (len(blocks) - 1)
            if y + height > 1092:
                return None
            layout.append((section, y, height, blocks))
            y += height + 16
        return layout

    def __call__(self, request: RenderInput):
        layout = self._analysis_layout(request.draft)
        if layout is None:
            return None
        if len(request.classifications) != len(CLASSIFICATIONS):
            raise ValueError("invalid_renderer_classifications")
        cover, draw = self._base(request, 1, "Daily Market Outlook", COMPACT_DISCLAIMER)
        for index, ((label, values), code) in enumerate(zip(CLASSIFICATIONS, request.classifications)):
            text, color = values[code]
            if index == 0:
                _panel(draw, (64, 305, 1016, 513))
                draw.text((93, 337), label.upper(), font=self.font(25, True), fill=CYAN, anchor="lt")
                draw.text((93, 391), text, font=self.font(60, True), fill=color, anchor="lt")
            else:
                row, column = divmod(index - 1, 2)
                x, y = 64 + column * 484, 542 + row * 168
                _panel(draw, (x, y, x + 468, y + 147))
                draw.text((x + 25, y + 26), label, font=self.font(25), fill=MUTED, anchor="lt")
                draw.text((x + 25, y + 68), text, font=self.font(42, True), fill=color, anchor="lt")

        analysis, draw = self._base(request, 2, "Market Interpretation", EXTENDED_DISCLAIMER)
        face = self.font(request.draft.body_px)
        for section, y, height, blocks in layout:
            _panel(draw, (64, y, 1016, y + height))
            draw.text((92, y + 24), section, font=self.font(37, True), fill=CYAN, anchor="lt")
            top = y + 75
            for block in blocks:
                for line in block:
                    draw.text((92, top), line, font=face, fill=WHITE, anchor="lt")
                    top += request.draft.body_px + 8
                top += 10
        return _png(cover), _png(analysis)
