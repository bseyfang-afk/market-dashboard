"""Editorial Library v1.0 applicability and coverage, separate from exact wording."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    topics: frozenset
    evidence: frozenset
    priority: int


LIMITATION_EVIDENCE = (
    "short_direction_uncertain",
    "medium_direction_uncertain",
    "horizons_diverge",
    "breadth_uncertain",
    "regional_relationship_uncertain",
    "regional_timing_material",
    "reviewed_event_pending_session",
    "both_horizons_uncertain",
)


def _rule(topics, evidence=(), priority=1):
    return Rule(frozenset(topics), frozenset(evidence), priority)


def analytical_rules(assessment, scenario):
    """Build the entry rules compatible with categorical inputs."""
    short = dict(Positive="P", Neutral="N", Negative="B")[assessment.short_term]
    medium = dict(Positive="P", Neutral="N", Negative="B")[assessment.medium_term]
    trend, breadth, vol = assessment.trend, assessment.participation, assessment.volatility
    trend_contrast = (short, trend) in {("P", "TD03"), ("B", "TD01")}
    breadth_contrast = (short, breadth) in {("P", "MP03"), ("B", "MP01")}
    trend_priority = 0 if trend_contrast else 2 if trend == "TD02" else 1
    breadth_priority = 0 if breadth_contrast else 1
    vol_priority = {"VE01": 2, "VE02": 1, "VE03": 0}[vol]
    breadth_topic = "participation_contrast" if breadth_contrast else "participation"
    vol_topic = "stressed_volatility" if vol == "VE03" else "volatility"
    mp = f"MP-ST{short}-{breadth[-2:]}"
    ve = f"VE-{short}{vol[-2:]}"
    regional = f"RA-{short}{assessment.alignment[-2:]}"
    trend_window = ("trend_five_sessions",)
    breadth_window = ("participation_five_sessions",)
    volatility_window = ("volatility_five_sessions",)
    # These explanations make a claim about realized price variability.
    realized_wording = {"VE-P01", "VE-P02", "VE-N02", "VE-N03"}
    rules = {
        f"{scenario}-MS01": _rule(("primary",)),
        f"{scenario}-WM01": _rule(("direction_explanation",)),
        f"{scenario}-{trend}-MS01": _rule(("trend",), trend_window, trend_priority),
        f"{trend}-WM01": _rule(("trend_explanation",), trend_window, trend_priority),
        f"{mp}-MS01": _rule((breadth_topic, "participation"), breadth_window, breadth_priority),
        f"{mp}-WM01": _rule(("participation_explanation",), breadth_window, breadth_priority),
        f"{trend}-{breadth}-MS01": _rule(
            ("trend", "participation"),
            trend_window + breadth_window,
            min(trend_priority, breadth_priority,
                0 if (trend, breadth) in {("TD01", "MP03"), ("TD03", "MP01")} else 2),
        ),
        f"{ve}-MS01": _rule((vol_topic, "volatility"), volatility_window, vol_priority),
        f"{ve}-WM01": _rule(
            ("volatility_explanation",),
            volatility_window + (("observed_volatility",) if ve in realized_wording else ()),
            vol_priority,
        ),
        f"{trend}-{vol}-MS01": _rule(
            ("trend", vol_topic, "volatility"),
            trend_window + volatility_window,
            min(trend_priority, vol_priority),
        ),
        "VE-ED-WM01": _rule(("volatility_education",), ("volatility_education_relevant",)),
        "VE-ED-WM02": _rule(("volatility_education",), ("implied_volatility_relevant",)),
        regional: _rule(("regional_alignment",), ("regional_five_sessions",)),
        f"{assessment.environment}-WM01": _rule(("headline_explanation",)),
    }
    if medium != "N":
        rules[f"MP-MT{medium}-{breadth[-2:]}"] = _rule(
            ("medium_term_participation",), breadth_window, breadth_priority
        )
    if vol == "VE01":
        rules["VE-ED-WM03"] = _rule(
            ("volatility_education",), volatility_window + ("volatility_education_relevant",), 2
        )
    limitations = (
        short == "N", medium == "N", scenario in {"S03", "S07"},
        breadth == "MP02", assessment.alignment == "RA03", True, True,
        scenario == "S05",
    )
    for index, (flag, eligible) in enumerate(zip(LIMITATION_EVIDENCE, limitations), 1):
        if eligible:
            topics = {flag, "uncertainty"}
            if index == 8:
                topics.update(LIMITATION_EVIDENCE[:2])
            evidence = (flag,)
            if index in {5, 6, 7}:
                evidence += ("regional_five_sessions",)
            rules[f"UL-WM{index:02d}"] = _rule(topics, evidence, 0)
    return rules


def monitoring_rank(assessment, scenario, topics, evidence, confirmed_contrast):
    """Return eligible approved monitoring IDs in priority order."""
    fallback = {
        "S01": "01", "S09": "01", "S02": "02", "S08": "02",
        "S03": "03", "S07": "03", "S04": "04", "S06": "04", "S05": "05",
    }[scenario]
    primary = f"DM-DIR{fallback}"
    direction_uncertainty = set(LIMITATION_EVIDENCE[:3]) | {LIMITATION_EVIDENCE[-1]}
    regional_uncertainty = set(LIMITATION_EVIDENCE[4:7])
    ranked = [(4, primary)]
    if topics & direction_uncertainty:
        ranked.append((0, primary))
    if confirmed_contrast:
        ranked.append((1, primary))
    if assessment.trend != "TD02" and "trend" in topics and "trend_five_sessions" in evidence:
        ranked.append((3, "DM-TD01" if assessment.trend == "TD01" else "DM-TD02"))
    if assessment.participation == "MP02" and "participation_five_sessions" in evidence:
        if "breadth_uncertain" in topics:
            ranked.append((0, "DM-MP01"))
        elif "participation" in topics:
            ranked.append((3, "DM-MP01"))
    if "participation_contrast" in topics and "participation_five_sessions" in evidence:
        ranked.append((1, "DM-MP02"))
    if assessment.volatility != "VE01" and "comparable_volatility_followup" in evidence:
        if "stressed_volatility" in topics:
            ranked.append((2, "DM-VE01"))
        elif "volatility" in topics:
            ranked.append((3, "DM-VE01"))
    if assessment.alignment != "RA01" and "regional_five_sessions" in evidence:
        if topics & regional_uncertainty:
            ranked.append((0, "DM-RA01"))
        elif "regional_alignment" in topics:
            ranked.append((3, "DM-RA01"))
    return tuple(dict.fromkeys(entry for _, entry in sorted(ranked)))
