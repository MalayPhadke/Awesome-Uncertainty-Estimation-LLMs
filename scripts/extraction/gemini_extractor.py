"""
Gemini-based paper metadata extractor.
Uses structured prompts with actual paper content to avoid hallucination.
"""

import json
import os
import re
from typing import Optional

import google.generativeai as genai

from .schema import (
    PaperMetadata,
    validate_paper_metadata,
    get_schema_prompt,
    generate_paper_id,
)


class GeminiExtractor:
    """Extract structured paper metadata using Gemini."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash"):
        """
        Initialize Gemini extractor.
        
        Args:
            api_key: Gemini API key (defaults to GEMINI_API_KEY env var)
            model: Gemini model to use
        """
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Gemini API key required. Set GEMINI_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(model)
    
    def extract(
        self,
        title: str,
        authors: list[str],
        year: int,
        venue: str,
        abstract: str,
        full_text: str,
        url: str,
        code_url: Optional[str] = None,
    ) -> PaperMetadata:
        """
        Extract structured metadata from paper content.
        
        Args:
            title: Paper title
            authors: List of author names
            year: Publication year
            venue: Conference/journal/arXiv
            abstract: Paper abstract
            full_text: Full paper text (can be truncated)
            url: Paper URL
            code_url: Optional code repository URL
        
        Returns:
            PaperMetadata with extracted fields
        """
        prompt = self._build_prompt(
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            abstract=abstract,
            full_text=full_text,
            code_url=code_url,
        )
        
        # Generate response
        response = self.model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(
                temperature=0.1,  # Low temperature for more deterministic output
                response_mime_type="application/json",
            ),
        )
        
        # Parse response
        try:
            result = json.loads(response.text)
        except json.JSONDecodeError as e:
            # Try to extract JSON from response
            result = self._extract_json_from_text(response.text)
            if result is None:
                raise ValueError(f"Failed to parse Gemini response as JSON: {e}")
        
        # Build metadata object with extracted + known values
        metadata = PaperMetadata(
            id=result.get("id") or generate_paper_id(authors[0] if authors else "unknown", year, title),
            title=title,  # Use known title, not extracted
            authors=authors,  # Use known authors
            year=year,  # Use known year
            venue=result.get("venue") or venue,
            link=url,
            code=result.get("code") or code_url or "",
            pillars=result.get("pillars", []),
            subtopics=result.get("subtopics", []),
            method_family=result.get("method_family", []),
            access_level=result.get("access_level", []),
            uncertainty_scope=result.get("uncertainty_scope", []),
            usage=result.get("usage", []),
            task_types=result.get("task_types", []),
            modalities=result.get("modalities", []),
            evaluation_axes=result.get("evaluation_axes", []),
            notes=result.get("notes", ""),
        )
        
        # Validate and report any issues
        errors = validate_paper_metadata(metadata)
        if errors:
            print(f"Warning: Some extracted values are invalid: {errors}")
            # Try to fix invalid values by removing them
            metadata = self._fix_invalid_values(metadata, errors)
        
        return metadata
    
    def _build_prompt(
        self,
        title: str,
        authors: list[str],
        year: int,
        venue: str,
        abstract: str,
        full_text: str,
        code_url: Optional[str],
    ) -> str:
        """Build extraction prompt with paper content."""
        
        schema_section = get_schema_prompt()
        
        prompt = f"""You are a research paper metadata extractor. Your task is to extract structured metadata from the provided paper content.

## CRITICAL INSTRUCTIONS

1. **ONLY use information explicitly stated in the paper content below.** Do NOT hallucinate or invent information.
2. **For classification fields**, choose ONLY from the allowed values listed.
3. **If information is not clearly present**, use the most reasonable default or leave the field empty.
4. **For "notes"**, provide a 1-3 sentence summary of the paper's main contribution based on the abstract and content.

{schema_section}

---

## Paper Information (Known Facts)

- **Title**: {title}
- **Authors**: {', '.join(authors)}
- **Year**: {year}
- **Venue**: {venue}
- **Code URL**: {code_url or 'Not provided'}

---

## Paper Abstract

{abstract}

---

## Paper Content

{full_text[:60000]}

---

## Your Task

Based on the paper content above, extract the metadata and return a valid JSON object following the schema. Remember:
- Use ONLY the allowed values for classification fields
- The "id" should be in format "authorYYYY_shortname" (e.g., "wang2024uncertainty")
- The "notes" should summarize the paper's key contribution in 1-3 sentences
- Focus on uncertainty, calibration, abstention, and related topics as this is a curated list for LLM uncertainty research

Return ONLY the JSON object, no other text.
"""
        return prompt
    
    def _extract_json_from_text(self, text: str) -> Optional[dict]:
        """Try to extract JSON object from text that might have extra content."""
        # Try to find JSON object in text
        match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        
        # Try to find JSON between code blocks
        match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        
        return None
    
    def _fix_invalid_values(self, metadata: PaperMetadata, errors: dict) -> PaperMetadata:
        """Remove invalid values from metadata fields."""
        from .schema import (
            ALLOWED_PILLARS, ALLOWED_SUBTOPICS, ALLOWED_METHOD_FAMILY,
            ALLOWED_ACCESS_LEVEL, ALLOWED_UNCERTAINTY_SCOPE, ALLOWED_USAGE,
            ALLOWED_TASK_TYPES, ALLOWED_MODALITIES, ALLOWED_EVALUATION_AXES,
        )
        
        field_allowed = {
            "pillars": ALLOWED_PILLARS,
            "subtopics": ALLOWED_SUBTOPICS,
            "method_family": ALLOWED_METHOD_FAMILY,
            "access_level": ALLOWED_ACCESS_LEVEL,
            "uncertainty_scope": ALLOWED_UNCERTAINTY_SCOPE,
            "usage": ALLOWED_USAGE,
            "task_types": ALLOWED_TASK_TYPES,
            "modalities": ALLOWED_MODALITIES,
            "evaluation_axes": ALLOWED_EVALUATION_AXES,
        }
        
        for field_name in errors:
            if field_name in field_allowed:
                allowed = field_allowed[field_name]
                current_values = getattr(metadata, field_name)
                valid_values = [v for v in current_values if v in allowed]
                setattr(metadata, field_name, valid_values)
        
        return metadata
