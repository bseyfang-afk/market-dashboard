"""Draft-only Streamlit entry point for editorial assessment and preview."""

from datetime import date, datetime
from hashlib import sha256
from os import environ
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

from editorial_engine.assessment import Assessment, review
from editorial_engine.caption import CaptionContext, CaptionMode, ReviewedSource
from editorial_engine.composition import REVIEW_REQUIREMENTS, ReviewedFindings
from editorial_engine.export import build_package
from editorial_engine.rendering import CLASSIFICATIONS, BrandedRenderer


ROOT = Path(__file__).resolve().parent
PREVIEW_CAPTION_BUDGET = 2000


def preview_renderer():
    return BrandedRenderer(
        environ.get("ARCTIC_EDITORIAL_BACKGROUND", ROOT / "assets" / "AS_Trend_Monitor.webp"),
        environ.get("ARCTIC_EDITORIAL_LOGO", ROOT / "assets" / "AS_Logo.webp"),
        environ.get("ARCTIC_EDITORIAL_FONT_REGULAR", "DejaVuSans.ttf"),
        environ.get("ARCTIC_EDITORIAL_FONT_BOLD", "DejaVuSans-Bold.ttf"),
        carousel_total=3,
    )


def hypothetical_inputs():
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
    return assessment, findings, CaptionContext(date(2026, 12, 17)), "hypothetical-streamlit-preview-v1"


ASSESSMENT_FIELDS = (
    "environment", "short_term", "medium_term", "trend", "participation", "volatility", "alignment",
)
EVIDENCE = {
    "trend_five_sessions": "Trend assessment covers five completed sessions",
    "participation_five_sessions": "Participation assessment covers five completed sessions",
    "volatility_five_sessions": "Volatility assessment covers five completed sessions",
    "regional_five_sessions": "Regional comparison uses five completed sessions per region",
    "observed_volatility": "Observed price variability supports the assessment",
    "implied_volatility_relevant": "Implied volatility is relevant to the assessment",
    "comparable_volatility_followup": "Volatility can be compared on the same basis in later sessions",
}
TOPICS = {
    "trend": "Trend development",
    "participation": "Market participation",
    "volatility": "Volatility environment",
    "regional_alignment": "Regional alignment",
}
LIMITATIONS = {
    "short_direction_uncertain": "Short-term direction is uncertain",
    "medium_direction_uncertain": "Medium-term direction is uncertain",
    "both_horizons_uncertain": "Direction is uncertain across both horizons",
    "horizons_diverge": "The two horizons point in opposing directions",
    "breadth_uncertain": "Market breadth is uncertain",
    "regional_relationship_uncertain": "The directional relationship between regions is uncertain",
    "regional_timing_material": "Regional session timing materially limits comparison",
}
PROMPTS = {
    "confirm_divergence": "I reviewed and confirmed the divergence",
    "explain_high_confidence_divergence": "I documented why high confidence is appropriate despite the divergence",
    "document_limitations": "I documented the material limitations",
    "obtain_additional_internal_approval": "The additional internal review is documented",
    "justify_breadth": "I documented the evidence supporting a broad headline",
}
REVIEW_REASONS = {
    "direction_environment": "Market direction versus the overall environment",
    "participation_environment": "Market participation versus the overall environment",
    "short_term_participation_contrast": "Short-term direction versus participation",
}


def manual_inputs():
    st.warning("Researched draft · Not for publication")
    st.caption("Use an authorized, manually researched ChartMill assessment. Keep notes in your internal research record.")
    day = st.date_input("Assessment date", value=datetime.now(ZoneInfo("Europe/Oslo")).date())
    selections = {}
    for field, (label, choices) in zip(ASSESSMENT_FIELDS, CLASSIFICATIONS):
        selections[field] = st.selectbox(label, tuple(choices), index=None,
                                         format_func=lambda code, options=choices: options[code][0])
    confidence = {"EC01": "Low", "EC02": "Moderate", "EC03": "High"}
    selections["confidence"] = st.selectbox("Editorial confidence (internal)", tuple(confidence),
                                            index=None, format_func=confidence.__getitem__)
    assessment = Assessment(
        **selections,
        independent_judgment_confirmed=st.checkbox("I used independent editorial judgment"),
        us_research_adequate=st.checkbox("US research is adequate"),
        europe_research_adequate=st.checkbox("European research is adequate"),
    )

    reference = st.text_input("Internal research reference").strip()
    permitted = st.checkbox("ChartMill was used within the approved manual research workflow")
    evidence = frozenset(st.multiselect("Reviewed evidence", tuple(EVIDENCE), format_func=EVIDENCE.__getitem__))
    topics = frozenset(st.multiselect("Material context", tuple(TOPICS), format_func=TOPICS.__getitem__))
    limitations = frozenset(st.multiselect("Documented material limitations", tuple(LIMITATIONS),
                                          format_func=LIMITATIONS.__getitem__))
    result = review(assessment)
    if result.input_issues:
        st.info("Complete all eight fields and confirm independent judgment and both research scopes.")
        return None

    st.subheader("Editorial review")
    for reason in result.reasons:
        if reason.severity:
            st.write(f"Level {reason.severity} · {REVIEW_REASONS[reason.code]}")
    if result.requires_revision:
        st.error("This assessment requires revision before a draft can be generated.")
        return None
    if "include_qualified_context" in result.requirements:
        st.info("Include the material context that explains the qualification.")
    if "disclose_material_uncertainty" in result.requirements and not limitations:
        st.info("Select the documented uncertainty to disclose in the draft.")

    # Scope review attestations to the exact current inputs within this preview session.
    revision = sha256(repr((assessment, day, reference, permitted, sorted(evidence), sorted(topics),
                            sorted(limitations))).encode()).hexdigest()
    resolved = frozenset(
        code for code in result.requirements if code in REVIEW_REQUIREMENTS
        and st.checkbox(PROMPTS[code], key=f"{revision}-{code}")
    )
    if not st.button("Generate researched draft"):
        return None
    if not reference or not permitted:
        st.error("Provide the reviewed internal research reference and confirm authorized ChartMill use.")
        return None

    findings = ReviewedFindings(evidence | limitations, topics | limitations, resolved_requirements=resolved)
    context = CaptionContext(day, CaptionMode.RESEARCHED_DRAFT, (ReviewedSource("ChartMill", reference, True),))
    return assessment, findings, context, revision


def main():
    st.set_page_config(page_title="Arctic.Signals | Editorial Preview", layout="wide")
    st.title("Daily Market Outlook")
    mode = st.radio("Preview mode", ("Hypothetical example", "Manual assessment"))
    if mode == "Hypothetical example":
        st.warning("Hypothetical draft · Not for publication")
        inputs = hypothetical_inputs()
    else:
        inputs = manual_inputs()
        if inputs is None:
            return
    assessment, findings, context, revision = inputs
    try:
        result = build_package(
            assessment, findings, context, revision, PREVIEW_CAPTION_BUDGET, preview_renderer(),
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
    st.caption("Append the approved How to read this outlook image as slide 03 / 03 when assembling the carousel.")
    st.subheader("Caption")
    label = "Hypothetical caption" if context.mode is CaptionMode.HYPOTHETICAL else "Researched draft caption"
    st.text_area(label, value=package.caption, height=420, disabled=True)


if __name__ == "__main__":
    main()
