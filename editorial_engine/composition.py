"""Select exact approved wording for a reviewed draft, without rendering or release."""

from dataclasses import dataclass, replace
import json
from pathlib import Path
from typing import Callable, Optional

from .assessment import Assessment, FIELDS, review
from .eligibility import LIMITATION_EVIDENCE, analytical_rules, monitoring_rank


@dataclass(frozen=True)
class ReviewedFindings:
    # These assertions are supplied by the editorial review, not inferred by the composer.
    evidence: frozenset[str] = frozenset()
    material_topics: frozenset[str] = frozenset()
    optional_topics: frozenset[str] = frozenset()
    resolved_requirements: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Entry:
    id: str
    section: str
    text: str
    coverage: frozenset[str]
    priority: int


@dataclass(frozen=True)
class Draft:
    slide: tuple[Entry, ...]
    caption: tuple[Entry, ...]
    body_px: int


@dataclass(frozen=True)
class CompositionResult:
    draft: Optional[Draft] = None
    blockers: tuple[str, ...] = ()


FitCheck = Callable[[Draft], bool]
REVIEW_REQUIREMENTS = {
    "confirm_divergence", "explain_high_confidence_divergence",
    "document_limitations", "obtain_additional_internal_approval", "justify_breadth",
}
SECTION_ORDER = {"Market structure": 0, "Why it matters": 1, "Developments to monitor": 2}
TOPIC_ORDER = (
    {"primary", "direction_explanation"},
    {"trend", "trend_explanation"},
    {"participation", "participation_contrast", "participation_explanation",
     "medium_term_participation"},
    {"volatility", "volatility_explanation", "volatility_education", "stressed_volatility"},
    {"regional_alignment"},
    {"headline_explanation"},
    {"uncertainty"},
)
EXPLANATIONS = frozenset({"explanation"})


def _load_entries():
    path = Path(__file__).with_name("language_v1.json")
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)["entries"]


_LIBRARY = _load_entries()


def _entry(entry_id, coverage, priority=1):
    record = _LIBRARY[entry_id]
    return Entry(entry_id, record["section"], record["text"], frozenset(coverage), priority)


def _display_order(entry):
    topic = next(
        (index for index, tags in enumerate(TOPIC_ORDER) if tags & entry.coverage),
        len(TOPIC_ORDER),
    )
    return SECTION_ORDER[entry.section], topic, entry.id


def _cover_sets(entries, required):
    """Enumerate complete, nonredundant covers using the rarest uncovered obligation."""
    by_topic = {topic: tuple(e for e in entries if topic in e.coverage) for topic in required}
    complete = set()

    def visit(selected, remaining):
        if not remaining:
            if all(
                (item.coverage & required) - frozenset().union(
                    *(other.coverage for other in selected if other != item)
                )
                for item in selected
            ):
                complete.add(frozenset(selected))
            return
        topic = min(remaining, key=lambda value: (len(by_topic[value]), value))
        for entry in by_topic[topic]:
            visit((*selected, entry), remaining - entry.coverage)

    visit((), required)
    return sorted(
        complete,
        key=lambda group: (
            len(group), sum(len(entry.text) for entry in group),
            tuple(sorted(entry.id for entry in group)),
        ),
    )


def compose(assessment: Assessment, findings: ReviewedFindings, fits: FitCheck):
    """Compose an editorial draft. The caller checks both formats and reserves disclosures."""
    consistency = review(assessment)
    if consistency.input_issues:
        return CompositionResult(blockers=consistency.input_issues)
    if consistency.requires_revision:
        return CompositionResult(blockers=("revise_assessment",))
    pending = REVIEW_REQUIREMENTS.intersection(consistency.requirements) - findings.resolved_requirements
    if pending:
        return CompositionResult(blockers=tuple(sorted(pending)))

    assessment = replace(
        assessment, **{field: enum(getattr(assessment, field)).value for field, enum in FIELDS.items()}
    )
    material = set(findings.material_topics)
    limitations = material.intersection(LIMITATION_EVIDENCE)
    if "disclose_material_uncertainty" in consistency.requirements and not limitations:
        return CompositionResult(blockers=("missing_documented_material_uncertainty",))
    required = material | {"primary", "explanation"}
    if assessment.volatility == "VE03":
        required.add("stressed_volatility")
    for reason in consistency.reasons:
        if reason.code == "short_term_participation_contrast":
            required.add("participation_contrast")
        if reason.code == "direction_environment" and reason.severity:
            required.add("headline_explanation")
        if reason.code == "participation_environment" and reason.severity:
            required.update(("participation", "headline_explanation"))

    rules = analytical_rules(assessment, consistency.scenario)
    candidates = []
    for entry_id, rule in rules.items():
        if rule.evidence - findings.evidence:
            continue
        # A trend/breadth combination repeats breadth when the explicit contrast is required.
        if {"trend", "participation"} <= rule.topics and "participation_contrast" in required:
            continue
        if rule.topics & set(LIMITATION_EVIDENCE) and not rule.topics & limitations:
            continue
        if entry_id == "UL-WM08" and not (
            "both_horizons_uncertain" in limitations
            or set(LIMITATION_EVIDENCE[:2]) <= limitations
        ):
            continue
        if entry_id.startswith(("ME02-", "ME04-")) and not (
            material - {"primary", "explanation", "headline_explanation", "uncertainty"}
            or "participation_contrast" in required
            or "stressed_volatility" in required
        ):
            continue
        entry = _entry(entry_id, rule.topics, rule.priority)
        if entry.section == "Why it matters":
            entry = replace(entry, coverage=entry.coverage | EXPLANATIONS)
        candidates.append(entry)

    available = frozenset().union(*(entry.coverage for entry in candidates))
    if required - available:
        return CompositionResult(
            blockers=tuple(f"missing_eligible_wording:{topic}" for topic in sorted(required - available))
        )
    questions = monitoring_rank(
        assessment, consistency.scenario, required, findings.evidence,
        any(r.code == "direction_environment" and r.severity == 2 for r in consistency.reasons),
    )
    # A monitoring question is selected by the approved priority independently of fit.
    question = _entry(questions[0], {"monitoring"})
    covers = _cover_sets(candidates, required)
    for body_px in range(36, 29, -1):
        for group in covers:
            mandatory = tuple(sorted((*group, question), key=_display_order))
            draft = Draft(mandatory, mandatory, body_px)
            if not fits(draft):
                continue
            covered = frozenset().union(*(entry.coverage - EXPLANATIONS for entry in group))
            for entry in sorted(candidates, key=lambda item: (item.priority, item.id)):
                topics = entry.coverage - EXPLANATIONS
                if topics & covered or not topics & findings.optional_topics:
                    continue
                proposal = replace(draft, slide=tuple(sorted((*draft.slide, entry), key=_display_order)))
                if fits(proposal):
                    draft = proposal
                    covered |= topics
            return CompositionResult(draft=draft)
    return CompositionResult(blockers=("approved_wording_does_not_fit",))
