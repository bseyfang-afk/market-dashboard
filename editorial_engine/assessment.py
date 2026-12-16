"""Categorical assessment and consistency checks for editorial drafts."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Direction(str, Enum):
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"


class Trend(str, Enum):
    IMPROVING = "TD01"
    STABLE = "TD02"
    DETERIORATING = "TD03"


class Participation(str, Enum):
    BROAD_STRENGTH = "MP01"
    MIXED = "MP02"
    BROAD_WEAKNESS = "MP03"


class Volatility(str, Enum):
    CALM = "VE01"
    ELEVATED = "VE02"
    STRESSED = "VE03"


class Alignment(str, Enum):
    ALIGNED = "RA01"
    DIVERGENT = "RA02"
    UNCLEAR = "RA03"


class Environment(str, Enum):
    BROAD_STRENGTH = "ME01"
    MODERATE_STRENGTH = "ME02"
    MIXED = "ME03"
    MODERATE_WEAKNESS = "ME04"
    BROAD_WEAKNESS = "ME05"


class Confidence(str, Enum):
    LOW = "EC01"
    MODERATE = "EC02"
    HIGH = "EC03"


FIELDS = {
    "short_term": Direction,
    "medium_term": Direction,
    "trend": Trend,
    "participation": Participation,
    "volatility": Volatility,
    "alignment": Alignment,
    "environment": Environment,
    "confidence": Confidence,
}


@dataclass(frozen=True)
class Assessment:
    short_term: Optional[Direction] = None
    medium_term: Optional[Direction] = None
    trend: Optional[Trend] = None
    participation: Optional[Participation] = None
    volatility: Optional[Volatility] = None
    alignment: Optional[Alignment] = None
    environment: Optional[Environment] = None
    confidence: Optional[Confidence] = None
    independent_judgment_confirmed: bool = False
    us_research_adequate: bool = False
    europe_research_adequate: bool = False


@dataclass(frozen=True)
class ReviewReason:
    code: str
    severity: int


@dataclass(frozen=True)
class ConsistencyReview:
    input_issues: tuple
    scenario: Optional[str] = None
    reasons: tuple = ()
    requirements: tuple = ()

    @property
    def severity(self):
        return max((reason.severity for reason in self.reasons), default=None)

    @property
    def requires_revision(self):
        return self.severity == 3


# Columns ME01 through ME05. Rows S01 through S09.
DIRECTION_REVIEW = (
    (0, 0, 1, 2, 3),
    (1, 0, 0, 2, 3),
    (2, 1, 0, 1, 2),
    (1, 0, 0, 2, 3),
    (2, 1, 0, 1, 2),
    (3, 2, 0, 0, 1),
    (2, 1, 0, 1, 2),
    (3, 2, 0, 0, 1),
    (3, 2, 1, 0, 0),
)

# Columns MP01 through MP03. Rows ME01 through ME05.
PARTICIPATION_REVIEW = (
    (0, 3, 3),
    (0, 0, 2),
    (1, 0, 1),
    (2, 0, 0),
    (3, 3, 0),
)

BREADTH_CONTRASTS = {
    (Direction.POSITIVE, Participation.BROAD_WEAKNESS),
    (Direction.NEGATIVE, Participation.BROAD_STRENGTH),
}


def review(assessment: Assessment) -> ConsistencyReview:
    """Evaluate a draft's categorical rules. Research and release gates are separate."""
    issues = []
    selections = {}
    for field, enum in FIELDS.items():
        value = getattr(assessment, field)
        if value is None:
            issues.append(f"missing_{field}")
            continue
        try:
            selections[field] = enum(value)
        except (ValueError, TypeError):
            issues.append(f"invalid_{field}")
    for field in (
        "independent_judgment_confirmed",
        "us_research_adequate",
        "europe_research_adequate",
    ):
        if getattr(assessment, field) is not True:
            issues.append(f"unconfirmed_{field}")
    if issues:
        return ConsistencyReview(tuple(issues))

    short_term = selections["short_term"]
    medium_term = selections["medium_term"]
    participation = selections["participation"]
    environment = selections["environment"]
    confidence = selections["confidence"]
    directions = tuple(Direction)
    scenario_index = directions.index(medium_term) * 3 + directions.index(short_term)
    environment_index = tuple(Environment).index(environment)
    participation_index = tuple(Participation).index(participation)
    reasons = [
        ReviewReason("direction_environment", DIRECTION_REVIEW[scenario_index][environment_index]),
        ReviewReason("participation_environment", PARTICIPATION_REVIEW[environment_index][participation_index]),
    ]
    if (short_term, participation) in BREADTH_CONTRASTS:
        reasons.append(ReviewReason("short_term_participation_contrast", 2))

    severity = max(reason.severity for reason in reasons)
    requirements = []
    if any(reason.severity == 1 for reason in reasons):
        requirements.append("include_qualified_context")
    if severity == 3:
        requirements.append("revise_assessment")
    if any(reason.severity == 2 for reason in reasons):
        requirements.append("confirm_divergence")
        if confidence == Confidence.HIGH:
            requirements.append("explain_high_confidence_divergence")
    if confidence == Confidence.LOW:
        requirements.extend((
            "document_limitations",
            "obtain_additional_internal_approval",
            "disclose_material_uncertainty",
        ))
        if environment in (Environment.BROAD_STRENGTH, Environment.BROAD_WEAKNESS):
            requirements.append("justify_breadth")
    return ConsistencyReview((), f"S{scenario_index + 1:02d}", tuple(reasons), tuple(requirements))
