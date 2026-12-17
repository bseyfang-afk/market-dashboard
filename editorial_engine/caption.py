"""Assemble the Daily Market Outlook caption from approved analytical text."""

from dataclasses import dataclass
from datetime import date
from enum import Enum

from .composition import Draft, SECTION_ORDER


MONTHS = ("January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December")

CHARTMILL_CREDIT = (
    "Market research: ChartMill (chartmill.com)\n\n"
    "Analysis and editorial interpretation: Arctic.Signals"
)

DISCLAIMER = """𝐃𝐢𝐬𝐜𝐥𝐚𝐢𝐦𝐞𝐫

Arctic.Signals describes, contextualizes and interprets financial market conditions exclusively for informational and educational purposes.

Its content reflects independent analytical and editorial assessments and is not intended to constitute investment advice, trading advice, investment recommendations or personalized financial guidance of any kind.

Arctic.Signals does not prescribe investment decisions, portfolio allocations or trading actions, nor does it recommend buying, selling or holding any financial instrument.

Readers are responsible for their own investment and trading decisions and should seek independent advice from a qualified financial professional where appropriate."""


class CaptionMode(Enum):
    HYPOTHETICAL = "hypothetical"
    RESEARCHED_DRAFT = "researched_draft"
    PUBLICATION_CANDIDATE = "publication_candidate"


@dataclass(frozen=True)
class ReviewedSource:
    """A source actually used, with an internal reference to the reviewed record."""
    provider: str
    record_reference: str
    approved_manual_workflow: bool = False
    public_credit: str = ""


@dataclass(frozen=True)
class CaptionContext:
    assessment_date: date
    mode: CaptionMode = CaptionMode.HYPOTHETICAL
    sources: tuple[ReviewedSource, ...] = ()
    reviewed_disclosures: tuple[str, ...] = ()


class CaptionOverflow(ValueError):
    """Exact wording and all required disclosures exceed the supplied budget."""


def _credits(context: CaptionContext):
    if context.mode is CaptionMode.HYPOTHETICAL:
        if context.sources or context.reviewed_disclosures:
            raise ValueError("hypothetical_caption_cannot_claim_research_or_disclosures")
        return ()
    if not context.sources:
        raise ValueError("missing_reviewed_research_provenance")

    credits = []
    providers = set()
    for source in context.sources:
        provider = source.provider.strip().casefold()
        if not provider or not source.record_reference.strip():
            raise ValueError("unresolved_research_provenance")
        if provider in providers:
            raise ValueError("duplicate_research_provider")
        providers.add(provider)
        if provider == "chartmill":
            if source.approved_manual_workflow is not True or source.public_credit:
                raise ValueError("invalid_chartmill_provenance")
            credits.append(CHARTMILL_CREDIT)
        elif source.public_credit.strip() and "chartmill" not in source.public_credit.casefold():
            credits.append(source.public_credit)
        else:
            raise ValueError("missing_or_inconsistent_reviewed_source_credit")
    return tuple(credits)


def assemble_caption(draft: Draft, context: CaptionContext, max_characters: int) -> str:
    """Return exact candidate text. Review, rights and release gates remain separate."""
    labels = {
        CaptionMode.HYPOTHETICAL: "Hypothetical draft · Not for publication",
        CaptionMode.RESEARCHED_DRAFT: "Draft · Not for publication",
        CaptionMode.PUBLICATION_CANDIDATE: None,
    }
    if not isinstance(context.mode, CaptionMode):
        raise ValueError("invalid_caption_mode")
    if type(max_characters) is not int or max_characters <= 0:
        raise ValueError("invalid_caption_budget")

    blocks = ["Arctic.Signals | Daily Market Outlook"]
    label = labels[context.mode]
    if label:
        blocks.append(label)
    assessment_date = context.assessment_date
    month = MONTHS[assessment_date.month - 1]
    date_text = f"{assessment_date.day} {month} {assessment_date.year}"
    blocks.append(f"Assessment date {date_text} · US and European equities")
    for section in SECTION_ORDER:
        lines = [entry.text for entry in draft.caption if entry.section == section]
        if not lines or (section == "Developments to monitor" and len(lines) != 1):
            raise ValueError(f"incomplete_caption_section:{section}")
        blocks.extend((section, " ".join(lines)))
    blocks.extend(_credits(context))
    blocks.extend(context.reviewed_disclosures)
    blocks.append(DISCLAIMER)

    caption = "\n\n".join(blocks)
    if len(caption) > max_characters:
        raise CaptionOverflow("required_caption_text_does_not_fit")
    return caption
