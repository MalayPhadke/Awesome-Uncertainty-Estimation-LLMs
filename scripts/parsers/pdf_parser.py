"""
PDF text extraction module.
Uses PyMuPDF (fitz) for robust PDF parsing.
"""

from pathlib import Path
from typing import Optional
import re


def extract_text_from_pdf(pdf_path: Path, max_pages: Optional[int] = None, max_chars: int = 100000) -> str:
    """
    Extract text from PDF file.
    
    Args:
        pdf_path: Path to PDF file
        max_pages: Maximum number of pages to extract (None = all)
        max_chars: Maximum characters to return (to fit LLM context)
    
    Returns:
        Extracted text as string
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ImportError("PyMuPDF is required. Install with: pip install pymupdf")
    
    doc = fitz.open(pdf_path)
    
    text_parts = []
    total_chars = 0
    
    pages_to_process = min(len(doc), max_pages) if max_pages else len(doc)
    
    for page_num in range(pages_to_process):
        if total_chars >= max_chars:
            break
        
        page = doc[page_num]
        page_text = page.get_text("text")
        
        # Clean up the text
        page_text = clean_pdf_text(page_text)
        
        text_parts.append(page_text)
        total_chars += len(page_text)
    
    doc.close()
    
    full_text = "\n\n".join(text_parts)
    
    # Truncate to max chars if needed
    if len(full_text) > max_chars:
        full_text = full_text[:max_chars] + "\n\n[Text truncated...]"
    
    return full_text


def clean_pdf_text(text: str) -> str:
    """
    Clean up extracted PDF text.
    
    - Remove excessive whitespace
    - Fix common encoding issues
    - Remove page headers/footers patterns
    """
    if not text:
        return ""
    
    # Replace multiple spaces with single space
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Replace multiple newlines with double newline
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    # Remove common artifacts
    text = re.sub(r'\x00', '', text)  # Null chars
    text = re.sub(r'', '', text)  # Form feeds
    
    # Fix ligatures
    ligature_map = {
        'ﬁ': 'fi',
        'ﬂ': 'fl',
        'ﬀ': 'ff',
        'ﬃ': 'ffi',
        'ﬄ': 'ffl',
    }
    for lig, replacement in ligature_map.items():
        text = text.replace(lig, replacement)
    
    # Remove hyphenation at line breaks (word-\nbreak -> wordbreak)
    text = re.sub(r'(\w)-\n(\w)', r'\1\2', text)
    
    return text.strip()


def extract_sections(text: str) -> dict:
    """
    Try to extract paper sections (abstract, introduction, method, etc.).
    Returns dict with section names as keys.
    """
    sections = {}
    
    # Common section headers (case insensitive)
    section_patterns = [
        (r'\babstract\b', 'abstract'),
        (r'\bintroduction\b', 'introduction'),
        (r'\brelated\s+work\b', 'related_work'),
        (r'\bbackground\b', 'background'),
        (r'\bmethod(?:ology|s)?\b', 'method'),
        (r'\bapproach\b', 'approach'),
        (r'\bexperiment(?:s|al)?\b', 'experiments'),
        (r'\bresults?\b', 'results'),
        (r'\bdiscussion\b', 'discussion'),
        (r'\bconclusion\b', 'conclusion'),
        (r'\blimitation\b', 'limitations'),
    ]
    
    # Find section positions
    section_positions = []
    for pattern, name in section_patterns:
        # Look for section headers (usually numbered or at start of line)
        full_pattern = rf'(?:^|\n)(?:\d+\.?\s*)?({pattern})\s*\n'
        matches = list(re.finditer(full_pattern, text, re.IGNORECASE))
        for match in matches:
            section_positions.append((match.start(), name))
    
    # Sort by position
    section_positions.sort(key=lambda x: x[0])
    
    # Extract text between sections
    for i, (pos, name) in enumerate(section_positions):
        end_pos = section_positions[i + 1][0] if i + 1 < len(section_positions) else len(text)
        section_text = text[pos:end_pos].strip()
        
        # Remove the header line
        lines = section_text.split('\n')
        if len(lines) > 1:
            section_text = '\n'.join(lines[1:]).strip()
        
        sections[name] = section_text
    
    return sections


def get_key_content(text: str, max_chars: int = 50000) -> str:
    """
    Extract key content from paper (abstract + intro + method).
    This is the content most relevant for classification.
    """
    sections = extract_sections(text)
    
    key_sections = ['abstract', 'introduction', 'method', 'approach', 'experiments']
    
    key_content = []
    total = 0
    
    for section in key_sections:
        if section in sections and total < max_chars:
            content = sections[section]
            remaining = max_chars - total
            if len(content) > remaining:
                content = content[:remaining] + "..."
            key_content.append(f"## {section.upper()}\n\n{content}")
            total += len(content)
    
    if key_content:
        return "\n\n".join(key_content)
    
    # Fallback: return first max_chars of text
    return text[:max_chars] if len(text) > max_chars else text
