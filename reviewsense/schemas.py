"""Public v1 response types for OpenAPI."""

from typing import Literal, NotRequired, TypedDict

type Label = Literal["NEGATIVE", "NEUTRAL", "POSITIVE"]
type Outcome = Label | Literal["UNKNOWN"]


class Result(TypedDict):
    prediction: Outcome
    has_known_vocabulary: bool
    model_score: float | None
    scores: dict[Label, float] | None


class Prediction(TypedDict):
    model_sha256: str
    result: Result


class Contribution(TypedDict):
    term: str
    contribution: float


class Explanation(TypedDict):
    decision_score: float
    intercept: float
    contributions: list[Contribution]
    remainder: float
    terms_withheld: bool


class Detail(Prediction):
    explanation: Explanation | None
    reason: Literal["no_known_vocabulary"] | None


class Row(TypedDict):
    row: int
    review: str
    result: Result


class Group(TypedDict):
    label: Outcome
    count: int
    percentage: float


class Summary(TypedDict):
    total: int
    known: int
    unknown: int
    summary: str
    distribution: list[Group]


class Keyword(TypedDict):
    phrase: str
    support: int
    eligible: int
    prevalence: float
    comparator_prevalence: float | None
    contrast_pp: float | None


class Batch(TypedDict):
    model_sha256: str
    rows: list[Row]
    summary: Summary
    keywords: dict[Literal["NEGATIVE", "POSITIVE"], list[Keyword]]


class Scores(TypedDict):
    accuracy: float
    macro_f1: float
    weighted_f1: float


class ClassScores(TypedDict):
    precision: float
    recall: float
    f1: float
    support: int


class Metrics(Scores):
    model_sha256: str
    package_version: str
    labels: list[Label]
    evaluated_at_utc: str
    train_rows: int
    test_rows: int
    per_class: dict[Label, ClassScores]
    confusion_matrix: list[list[int]]
    majority: Scores
    abstention_applied: Literal[False]


class Problem(TypedDict):
    code: str
    message: str
    row: NotRequired[int]


class Failure(TypedDict):
    error: Problem
