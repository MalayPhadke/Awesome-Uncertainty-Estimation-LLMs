"""Extraction module for paper metadata using Gemini."""

from .schema import (
    PaperMetadata,
    validate_paper_metadata,
    get_schema_prompt,
    generate_paper_id,
    ALLOWED_PILLARS,
    ALLOWED_SUBTOPICS,
    ALLOWED_METHOD_FAMILY,
    ALLOWED_ACCESS_LEVEL,
    ALLOWED_UNCERTAINTY_SCOPE,
    ALLOWED_USAGE,
    ALLOWED_TASK_TYPES,
    ALLOWED_MODALITIES,
    ALLOWED_EVALUATION_AXES,
)
from .gemini_extractor import GeminiExtractor

__all__ = [
    "PaperMetadata",
    "validate_paper_metadata",
    "get_schema_prompt",
    "generate_paper_id",
    "GeminiExtractor",
    "ALLOWED_PILLARS",
    "ALLOWED_SUBTOPICS",
    "ALLOWED_METHOD_FAMILY",
    "ALLOWED_ACCESS_LEVEL",
    "ALLOWED_UNCERTAINTY_SCOPE",
    "ALLOWED_USAGE",
    "ALLOWED_TASK_TYPES",
    "ALLOWED_MODALITIES",
    "ALLOWED_EVALUATION_AXES",
]
