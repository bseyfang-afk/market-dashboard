"""Draft-only Streamlit entry point for the hypothetical editorial package."""

from datetime import date
from os import environ
from pathlib import Path

import streamlit as st

from editorial_engine.assessment import Assessment
from editorial_engine.caption import CaptionContext
from editorial_engine.composition import ReviewedFindings
from editorial_engine.export import build_package
from editorial_engine.rendering import BrandedRenderer


ROOT = Path(__file__).resolve().parent
PREVIEW_CAPTION_BUDGET = 2000


def preview_renderer():
    return BrandedRenderer(
        environ.get("ARCTIC_EDITORIAL_BACKGROUND", ROOT / "assets" / "AS_Trend_Monitor.webp"),
        environ.get("ARCTIC_EDITORIAL_LOGO", ROOT / "assets" / "AS_Logo.webp"),
        environ.get("ARCTIC_EDITORIAL_FONT_REGULAR", "DejaVuSans.ttf"),
        environ.get("ARCTIC_EDITORIAL_FONT_BOLD", "DejaVuSans-Bold.ttf"),
    )


def main():
    st.set_page_config(page_title="Arctic.Signals | Editorial Preview", layout="wide")
    st.title("Daily Market Outlook")
    st.warning("Hypothetical draft · Not for publication")
    st.caption("Fixed example for checking the two slides and caption before connecting live editorial inputs.")

    assessment = Assessment(
        short_term="Positive", medium_term="Positive", trend="TD03",
        participation="MP03", volatility="VE03", alignment="RA01",
        environment="ME02", confidence="EC02", independent_judgment_confirmed=True,
        us_research_adequate=True, europe_research_adequate=True,
    )
    findings = ReviewedFindings(
        evidence=frozenset({
            "trend_five_sessions", "participation_five_sessions", "volatility_five_sessions",
        }),
        material_topics=frozenset({"trend"}),
        resolved_requirements=frozenset({"confirm_divergence"}),
    )
    try:
        result = build_package(
            assessment, findings, CaptionContext(date(2026, 12, 17)),
            "hypothetical-streamlit-preview-v1", PREVIEW_CAPTION_BUDGET, preview_renderer(),
        )
    except OSError:
        st.error("The editorial preview could not load its artwork, logo, or fonts.")
        return
    except ValueError as error:
        st.error(f"The editorial package failed validation ({error}).")
        return

    if result.package is None:
        st.error("The editorial package could not be composed within the preview layout.")
        st.code("\n".join(result.blockers), language=None)
        return

    package = result.package
    overview, interpretation = st.columns(2)
    with overview:
        st.subheader("Assessment overview")
        st.image(package.slide_one)
    with interpretation:
        st.subheader("Market interpretation")
        st.image(package.slide_two)
    st.subheader("Caption")
    st.text_area("Hypothetical caption", value=package.caption, height=420, disabled=True)


if __name__ == "__main__":
    main()
