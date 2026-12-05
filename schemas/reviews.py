"""Pydantic v2 input/output schemas for the 4-step customer-review pipeline.

P1 review_extractor     ReviewInput        -> ExtractionOutput
P2 sentiment_classifier ClassifierInput    -> ClassificationOutput
P3 escalation_validator EscalationInput    -> EscalationOutput     (business rules from config/rules.yaml)
P4 insight_summarizer   SummaryInput       -> InsightSummary
"""
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from .common import (ASPECT_IDS, LEVEL_RANK, RULES, RULES_BY_ID, TEAM_IDS, norm,
                     rule_error)

# ---------- enums (aspect list comes from the rules file) ----------
Aspect = Enum("Aspect", {a: a for a in ASPECT_IDS}, type=str)


class Channel(str, Enum):
    app = "app"
    website = "website"
    store = "store"
    marketplace = "marketplace"
    social = "social"


class Sentiment(str, Enum):
    positive = "positive"
    neutral = "neutral"
    negative = "negative"
    mixed = "mixed"


class Level(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    none = "none"


AspectSentimentLabel = Literal["positive", "neutral", "negative"]
PiiType = Literal["name", "phone", "email", "upi_id", "address", "other"]


def _ctx_input(info: ValidationInfo) -> dict:
    return (info.context or {}).get("input") or {}


def _check_review_id(review_id: str, info: ValidationInfo):
    inp = _ctx_input(info)
    if inp.get("review_id") and inp["review_id"] != review_id:
        raise ValueError(f"review_id must be '{inp['review_id']}' (copied from the input), got '{review_id}'")


# ---------- P1: extraction ----------
class ReviewInput(BaseModel):
    review_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")
    channel: Channel
    text: str = Field(min_length=3, max_length=4000)
    star_rating: Optional[int] = Field(default=None, ge=1, le=5)


class AspectMention(BaseModel):
    aspect: Aspect
    evidence: str = Field(min_length=3, max_length=300, description="exact words quoted from the review")


class ExtractionOutput(BaseModel):
    review_id: str
    language: str = Field(min_length=2, max_length=20, description="en, hi, hinglish, ...")
    product_or_store: Optional[str] = Field(default=None, max_length=120)
    about_our_business: bool = Field(default=True, description="false if the complaint is really about someone else or an external issue")
    off_topic_reason: Optional[str] = Field(default=None, max_length=200)
    mentions: list[AspectMention] = Field(default_factory=list, max_length=10)
    pain_point: Optional[str] = Field(default=None, max_length=150, description="the customer's main problem in a few words, null if none")
    needs_guidance: bool = Field(default=False, description="true if the customer does not know what to do next")
    contains_pii: bool
    pii_types: list[PiiType] = Field(default_factory=list)

    @model_validator(mode="after")
    def check(self, info: ValidationInfo):
        _check_review_id(self.review_id, info)
        if self.contains_pii != bool(self.pii_types):
            raise ValueError("contains_pii must be true exactly when pii_types is not empty")
        if not self.about_our_business and not (self.off_topic_reason and len(self.off_topic_reason) >= 5):
            raise ValueError("when about_our_business is false, off_topic_reason must explain why")
        text = norm(_ctx_input(info).get("text", ""))
        if text:
            for m in self.mentions:
                if norm(m.evidence) not in text:
                    raise ValueError(f"evidence '{m.evidence}' is not quoted word-for-word from the review")
        return self


# ---------- P2: classification ----------
class ClassifierInput(BaseModel):
    review_id: str
    text: str = Field(min_length=3, max_length=4000)
    star_rating: Optional[int] = Field(default=None, ge=1, le=5)
    mentions: list[AspectMention]


class AspectSentiment(BaseModel):
    aspect: Aspect
    sentiment: AspectSentimentLabel


class ClassificationOutput(BaseModel):
    review_id: str
    overall_sentiment: Sentiment
    aspect_sentiments: list[AspectSentiment] = Field(default_factory=list, max_length=10)
    primary_category: Aspect
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def check(self, info: ValidationInfo):
        _check_review_id(self.review_id, info)
        labels = {a.sentiment for a in self.aspect_sentiments}
        aspects = {a.aspect for a in self.aspect_sentiments}
        if aspects and self.primary_category not in aspects:
            raise ValueError("primary_category must be one of the aspects in aspect_sentiments")
        if self.overall_sentiment == Sentiment.mixed and not {"positive", "negative"} <= labels:
            raise ValueError("overall_sentiment 'mixed' needs at least one positive and one negative aspect")
        # Business rule 1: when text and rating disagree, the star rating wins (other customers see it).
        rating = _ctx_input(info).get("star_rating")
        if rating is not None and rating >= 4 and self.overall_sentiment == Sentiment.negative:
            raise rule_error(f"a {rating}-star review cannot be overall negative (the rating wins; use mixed or positive)")
        if rating is not None and rating <= 2 and self.overall_sentiment == Sentiment.positive:
            raise rule_error(f"a {rating}-star review cannot be overall positive (the rating wins; use mixed or negative)")
        # Business rule 2: the primary category is the thing that hurt the customer most.
        negative = {a.aspect for a in self.aspect_sentiments if a.sentiment == "negative"}
        if negative and self.primary_category not in negative:
            raise rule_error("primary_category must be a negative aspect (the thing that hurt the customer most)")
        return self


# ---------- P3: escalation (business-rule validator) ----------
class EscalationInput(BaseModel):
    review_id: str
    text: str = Field(min_length=3, max_length=4000)
    star_rating: Optional[int] = Field(default=None, ge=1, le=5)
    about_our_business: bool = True
    classification: ClassificationOutput


class EscalationOutput(BaseModel):
    review_id: str
    escalate: bool
    level: Level
    team: Optional[str] = None
    also_notify: list[str] = Field(default_factory=list, description="other teams whose rules also fired")
    triggered_rules: list[str] = Field(default_factory=list)
    rationale: str = Field(min_length=20, max_length=400)

    @model_validator(mode="after")
    def business_rules(self, info: ValidationInfo):
        _check_review_id(self.review_id, info)
        for rid in self.triggered_rules:
            if rid not in RULES_BY_ID:
                raise rule_error(f"unknown rule id '{rid}' (allowed: {sorted(RULES_BY_ID)})")
        policy = RULES.get("escalation_policy", {})
        if policy.get("ignore_not_about_us", True) and _ctx_input(info).get("about_our_business") is False and self.escalate:
            raise rule_error("reviews that are not about our business are never escalated")
        if not self.escalate:
            if self.level != Level.none or self.team or self.triggered_rules or self.also_notify:
                raise rule_error("when escalate is false, level must be 'none', team null, also_notify and triggered_rules empty")
            return self
        if self.level == Level.none:
            raise rule_error("an escalated review needs a level P1, P2 or P3")
        if not self.triggered_rules:
            raise rule_error("an escalated review must name at least one triggered rule")
        if self.team not in TEAM_IDS:
            raise rule_error(f"team must be one of {TEAM_IDS}")
        for rid in self.triggered_rules:
            rule = RULES_BY_ID[rid]
            if LEVEL_RANK[self.level.value] > LEVEL_RANK[rule["min_level"]]:
                raise rule_error(f"rule {rid} requires level {rule['min_level']} or more urgent, got {self.level.value}")
        best = min(LEVEL_RANK[RULES_BY_ID[r]["min_level"]] for r in self.triggered_rules)
        owners = {RULES_BY_ID[r]["team"] for r in self.triggered_rules if LEVEL_RANK[RULES_BY_ID[r]["min_level"]] == best}
        if self.team not in owners:
            raise rule_error(f"the most urgent triggered rule routes to {sorted(owners)}, got '{self.team}'")
        bad = [t for t in self.also_notify if t not in TEAM_IDS or t == self.team]
        if bad:
            raise ValueError(f"also_notify has unknown teams or repeats the owner team: {bad}")
        if RULES.get("escalation_policy", {}).get("notify_all_triggered_teams", True):
            missing = {RULES_BY_ID[r]["team"] for r in self.triggered_rules} - {self.team} - set(self.also_notify)
            if missing:
                raise rule_error(f"every team whose rule fired must be notified; add {sorted(missing)} to also_notify")
        return self


# ---------- P4: weekly insight summary ----------
class ReviewDigest(BaseModel):
    review_id: str
    overall_sentiment: Sentiment
    primary_category: Aspect
    escalate: bool
    level: Level
    snippet: str = Field(max_length=300)


class SummaryInput(BaseModel):
    period: str = Field(min_length=4, max_length=40)
    scope: str = Field(min_length=2, max_length=80, description="store, region or category the summary is for")
    reviews: list[ReviewDigest] = Field(min_length=2, max_length=100)


class Theme(BaseModel):
    aspect: Aspect
    sentiment: AspectSentimentLabel
    review_count: int = Field(ge=1)
    example_review_ids: list[str] = Field(min_length=1, max_length=5)


class SampleReview(BaseModel):
    review_id: str
    quote: str = Field(min_length=5, max_length=300, description="words copied from the review snippet")


class InsightSummary(BaseModel):
    period: str
    scope: str
    headline: str = Field(min_length=10, max_length=160)
    pain_points: list[str] = Field(min_length=1, max_length=5, description="key customer problems, most harmful first")
    what_customers_love: list[str] = Field(default_factory=list, max_length=5)
    sample_reviews: list[SampleReview] = Field(min_length=1, max_length=5)
    themes: list[Theme] = Field(min_length=1, max_length=RULES.get("summary", {}).get("max_themes", 5))
    escalated_review_ids: list[str] = Field(default_factory=list)
    actions: list[str] = Field(min_length=1, max_length=5)
    summary: str = Field(min_length=60, max_length=900)

    @model_validator(mode="after")
    def check(self, info: ValidationInfo):
        reviews = _ctx_input(info).get("reviews") or []
        if not reviews:
            return self
        ids = {r["review_id"] for r in reviews}
        cited = (set(self.escalated_review_ids) | {i for t in self.themes for i in t.example_review_ids}
                 | {s.review_id for s in self.sample_reviews})
        snippets = {r["review_id"]: norm(r.get("snippet", "")) for r in reviews}
        for smp in self.sample_reviews:
            if smp.review_id in snippets and norm(smp.quote) not in snippets[smp.review_id]:
                raise ValueError(f"sample review quote for {smp.review_id} must be copied from its snippet")
        unknown = cited - ids
        if unknown:
            raise ValueError(f"cites review ids that are not in the input: {sorted(unknown)}")
        for t in self.themes:
            if t.review_count > len(reviews):
                raise ValueError(f"theme {t.aspect.value} counts {t.review_count} reviews but the input has {len(reviews)}")
        if RULES.get("summary", {}).get("must_list_all_escalations", True):
            must = {r["review_id"] for r in reviews if r.get("escalate")}
            missing = must - set(self.escalated_review_ids)
            if missing:
                raise rule_error(f"every escalated review must be listed; missing {sorted(missing)}")
        return self
