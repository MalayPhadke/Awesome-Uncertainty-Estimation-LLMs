"""
Schema definitions for paper metadata extraction.
Contains allowed values for all classification fields and validation functions.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import json


# ============================================================================
# Allowed values for categorical fields
# ============================================================================

ALLOWED_PILLARS = {
    "evaluation-survey",
    "uncertainty", 
    "reliability",
    "robustness",
    "resource"
}

ALLOWED_SUBTOPICS = {
    # evaluation-survey
    "survey-eval", "survey-uncertainty", "survey-robustness", "survey-trustworthiness",
    # uncertainty
    "uncertainty-estimation", "calibration", "ambiguity", "confidence", "active-learning",
    # reliability
    "hallucination", "truthfulness", "reasoning", "prompt-engineering",
    "instruction-rlhf", "tools-apis", "fine-tuning",
    # robustness
    "invariance", "distribution-shift", "ood",
    "adaptation-generalization", "adversarial", "attribution", "causality"
}

ALLOWED_METHOD_FAMILY = {
    "token-probability", "semantic-diversity", "conformal",
    "bayesian", "ensemble", "verbalized", "supervised-head",
    "graph-based", "attention-based", "input-perturbation",
    "mc-sampling", "post-hoc-calibration", "other"
}

ALLOWED_ACCESS_LEVEL = {
    "api-black-box", "logits-open", "weights-open", "ensemble-required"
}

ALLOWED_UNCERTAINTY_SCOPE = {
    "epistemic", "aleatoric", "total", "decomposition"
}

ALLOWED_USAGE = {
    "abstention", "calibration", "re-ranking",
    "self-correction", "ood-detection", "active-learning",
    "safety-filtering", "evaluation-only"
}

ALLOWED_TASK_TYPES = {
    "qa", "reasoning", "nlg", "classification",
    "code", "safety-toxicity", "retrieval-rag",
    "explanations", "other"
}

ALLOWED_MODALITIES = {
    "text", "vision-text", "audio-text", "speech-only", "other"
}

ALLOWED_EVALUATION_AXES = {
    "calibration-ece", "brier-nll", "selective-classification",
    "ranking-auroc", "ood-benchmarks", "robustness-attacks",
    "human-uncertainty", "benchmark-suite"
}


# ============================================================================
# Paper Metadata Schema
# ============================================================================

@dataclass
class PaperMetadata:
    """Structured paper metadata matching skeleton.json format."""
    
    # Basic info
    id: str
    title: str
    authors: List[str]
    year: int
    venue: str
    link: str
    code: str = ""
    
    # Classification
    pillars: List[str] = field(default_factory=list)
    subtopics: List[str] = field(default_factory=list)
    method_family: List[str] = field(default_factory=list)
    access_level: List[str] = field(default_factory=list)
    uncertainty_scope: List[str] = field(default_factory=list)
    usage: List[str] = field(default_factory=list)
    task_types: List[str] = field(default_factory=list)
    modalities: List[str] = field(default_factory=list)
    evaluation_axes: List[str] = field(default_factory=list)
    
    # Notes
    notes: str = ""
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "venue": self.venue,
            "link": self.link,
            "code": self.code,
            "pillars": self.pillars,
            "subtopics": self.subtopics,
            "method_family": self.method_family,
            "access_level": self.access_level,
            "uncertainty_scope": self.uncertainty_scope,
            "usage": self.usage,
            "task_types": self.task_types,
            "modalities": self.modalities,
            "evaluation_axes": self.evaluation_axes,
            "notes": self.notes
        }
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)
    
    @classmethod
    def from_dict(cls, data: dict) -> "PaperMetadata":
        """Create from dictionary."""
        return cls(
            id=data.get("id", ""),
            title=data.get("title", ""),
            authors=data.get("authors", []),
            year=data.get("year", 0),
            venue=data.get("venue", ""),
            link=data.get("link", ""),
            code=data.get("code", ""),
            pillars=data.get("pillars", []),
            subtopics=data.get("subtopics", []),
            method_family=data.get("method_family", []),
            access_level=data.get("access_level", []),
            uncertainty_scope=data.get("uncertainty_scope", []),
            usage=data.get("usage", []),
            task_types=data.get("task_types", []),
            modalities=data.get("modalities", []),
            evaluation_axes=data.get("evaluation_axes", []),
            notes=data.get("notes", "")
        )


# ============================================================================
# Validation Functions
# ============================================================================

def validate_list_field(values: List[str], allowed: set, field_name: str) -> List[str]:
    """Validate list field values against allowed set. Return list of invalid values."""
    invalid = [v for v in values if v not in allowed]
    return invalid


def validate_paper_metadata(metadata: PaperMetadata) -> dict:
    """
    Validate paper metadata against schema.
    Returns dict with field names as keys and lists of invalid values.
    Empty dict means all valid.
    """
    errors = {}
    
    validations = [
        (metadata.pillars, ALLOWED_PILLARS, "pillars"),
        (metadata.subtopics, ALLOWED_SUBTOPICS, "subtopics"),
        (metadata.method_family, ALLOWED_METHOD_FAMILY, "method_family"),
        (metadata.access_level, ALLOWED_ACCESS_LEVEL, "access_level"),
        (metadata.uncertainty_scope, ALLOWED_UNCERTAINTY_SCOPE, "uncertainty_scope"),
        (metadata.usage, ALLOWED_USAGE, "usage"),
        (metadata.task_types, ALLOWED_TASK_TYPES, "task_types"),
        (metadata.modalities, ALLOWED_MODALITIES, "modalities"),
        (metadata.evaluation_axes, ALLOWED_EVALUATION_AXES, "evaluation_axes"),
    ]
    
    for values, allowed, field_name in validations:
        invalid = validate_list_field(values, allowed, field_name)
        if invalid:
            errors[field_name] = invalid
    
    return errors


def generate_paper_id(first_author: str, year: int, title: str) -> str:
    """Generate paper ID in format: authorYYYY_short_name."""
    # Get last name of first author
    author_parts = first_author.strip().split()
    last_name = author_parts[-1].lower() if author_parts else "unknown"
    
    # Get first meaningful word from title (skip common words)
    skip_words = {"a", "an", "the", "on", "for", "of", "in", "to", "and", "with"}
    title_words = title.lower().split()
    short_name = "paper"
    for word in title_words:
        # Clean word of punctuation
        clean_word = ''.join(c for c in word if c.isalnum())
        if clean_word and clean_word not in skip_words:
            short_name = clean_word
            break
    
    return f"{last_name}{year}_{short_name}"


def get_schema_prompt() -> str:
    """Generate schema description for LLM prompt."""
    return f"""
## Output Schema

You must output a JSON object with the following fields. Use ONLY the allowed values listed for each field.

### Basic Fields (extract from paper):
- "id": string - Format: "authorYYYY_short_name" (e.g., "chen2024uncertainty")
- "title": string - Exact paper title
- "authors": array of strings - List of author names
- "year": integer - Publication year
- "venue": string - Conference, journal, or "arXiv"
- "link": string - Paper URL
- "code": string - GitHub repo URL if mentioned, otherwise ""

### Classification Fields (choose from allowed values):

**pillars** (choose 1-2): {sorted(ALLOWED_PILLARS)}

**subtopics** (choose 1-3): {sorted(ALLOWED_SUBTOPICS)}

**method_family** (choose 1-3): {sorted(ALLOWED_METHOD_FAMILY)}

**access_level** (choose 1-2): {sorted(ALLOWED_ACCESS_LEVEL)}

**uncertainty_scope** (choose 1-2): {sorted(ALLOWED_UNCERTAINTY_SCOPE)}

**usage** (choose 1-3): {sorted(ALLOWED_USAGE)}

**task_types** (choose 1-3): {sorted(ALLOWED_TASK_TYPES)}

**modalities** (choose 1-2): {sorted(ALLOWED_MODALITIES)}

**evaluation_axes** (choose 1-3): {sorted(ALLOWED_EVALUATION_AXES)}

**notes**: string - 1-3 line summary of the paper's main contribution
"""
