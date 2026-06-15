"""V3 Pydantic + Mongo document models. Sprint 1 schemas only.

Per DCP-039 (ATTR Store append-only) and DCP-045 (immutable historical
documents), all behavioural-truth-carrying collections are append-only.
Sprint 1 only scaffolds AssessmentSession / QuestionResponse / RuntimeTrace /
ConfigVersion — the rest land in later sprints.
"""
from .base import PyObjectId, BaseDocument
from .assessment import AssessmentSession, QuestionResponse
from .trace import RuntimeTrace
from .version_ledger import ConfigVersion

__all__ = [
    "PyObjectId",
    "BaseDocument",
    "AssessmentSession",
    "QuestionResponse",
    "RuntimeTrace",
    "ConfigVersion",
]
