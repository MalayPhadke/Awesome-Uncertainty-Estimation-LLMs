#!/usr/bin/env python3
"""
Automated paper information extractor using Gemini AI.
Extracts structured metadata from research papers on uncertainty estimation in LLMs
and populates the papers database following the skeleton.json schema.
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional

try:
    import arxiv
except ImportError:
    arxiv = None

try:
    import requests
except ImportError:
    requests = None

try:
    import google.generativeai as genai
except ImportError:
    print("Error: google-generativeai is required. Install with: pip install google-generativeai")
    sys.exit(1)

GEMINI_MODEL = "gemini-2.5-flash"

EXTRACTION_PROMPT = """Extract paper metadata as JSON.

Paper info provided below. Extract:
- id: lastname+year+underscore+2word_topic (example: kuhn2023_semantic_entropy)
- title: exact title
- authors: list all authors
- year: publication year
- venue: where published
- link: use URL provided
- code: github URL if mentioned, else empty string
- pillars: pick from [evaluation-survey, uncertainty, reliability, robustness, resource]
- subtopics: examples - uncertainty-estimation, calibration, hallucination, ood
- method_family: examples - token-probability, semantic-diversity, bayesian, ensemble
- access_level: [api-black-box, logits-open, weights-open, ensemble-required]
- uncertainty_scope: [epistemic, aleatoric, total, decomposition]
- usage: abstention, calibration, ood-detection, etc
- task_types: qa, reasoning, nlg, classification, code, etc
- modalities: [text, vision-text, audio-text, other]
- evaluation_axes: calibration-ece, selective-classification, etc
- notes: 1-2 line summary

Return valid JSON only.
"""

def extract_arxiv_id(url: str) -> Optional[str]:
    """Extract arXiv ID from URL."""
    patterns = [
        r'arxiv.org/abs/([\d.]+)',
        r'arxiv.org/pdf/([\d.]+)',
        r'ar5iv.org/abs/([\d.]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def fetch_arxiv_paper(arxiv_id: str) -> Optional[Dict[str, Any]]:
    """Fetch paper metadata and abstract from arXiv API."""
    if arxiv is None:
        print("⚠ arxiv package not installed - cannot fetch paper details")
        return None
    
    try:
        search = arxiv.Search(id_list=[arxiv_id])
        paper = next(search.results())
        
        return {
            'title': paper.title,
            'authors': [author.name for author in paper.authors],
            'abstract': paper.summary,
            'published': paper.published.year,
            'pdf_url': paper.pdf_url,
            'categories': paper.categories,
        }
    except Exception as e:
        print(f"⚠ Failed to fetch arXiv paper {arxiv_id}: {e}")
        return None

class PaperExtractor:
    def __init__(self, api_key: str, model_name: str = GEMINI_MODEL):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        self.max_retries = 3
        self.base_delay = 2.0
    
    def extract_paper_info(self, paper_url: str) -> Optional[Dict[str, Any]]:
        """Extract structured information from a paper URL using Gemini."""
        print(f"🔍 Analyzing paper from URL: {paper_url}")
        
        # Try to fetch arXiv metadata as an optimization (but not required)
        arxiv_id = extract_arxiv_id(paper_url)
        hint_text = ""
        
        if arxiv_id:
            print(f"📄 Detected arXiv paper: {arxiv_id}")
            paper_info = fetch_arxiv_paper(arxiv_id)
            
            if paper_info:
                print(f"✓ Fetched metadata from arXiv API for context")
                print(f"  Title: {paper_info['title'][:80]}...")
                print(f"  Authors: {', '.join(paper_info['authors'][:3])}{'...' if len(paper_info['authors']) > 3 else ''}")
                print(f"  Year: {paper_info['published']}")
                
                # Provide as hints but Gemini will still fetch the actual paper
                hint_text = f"\n\nHINT (from arXiv API - verify with actual paper):\nTitle: {paper_info['title']}\nAuthors: {', '.join(paper_info['authors'])}\nYear: {paper_info['published']}\nAbstract: {paper_info['abstract'][:500]}..."
        
        # Let Gemini fetch and analyze the paper directly from the URL
        # This works for arXiv, OpenReview, ACL Anthology, and other public papers
        prompt = f"{EXTRACTION_PROMPT}\n\nPaper URL to fetch and analyze: {paper_url}{hint_text}"
        
        for attempt in range(self.max_retries):
            try:
                print(f"Extracting paper information (attempt {attempt + 1}/{self.max_retries})...")
                
                response = self.model.generate_content(
                    prompt,
                    generation_config={
                        "temperature": 0.0,
                        "response_mime_type": "application/json",
                    }
                )
                
                if response.text:
                    try:
                        paper_data = json.loads(response.text)
                        print("✓ Successfully extracted paper information")
                        return paper_data
                    except json.JSONDecodeError as e:
                        print(f"✗ Failed to parse JSON: {e}")
                        print(f"  Response: {response.text[:300]}...")
                        if attempt < self.max_retries - 1:
                            print(f"  Retrying in {self.base_delay}s...")
                            time.sleep(self.base_delay)
                            continue
                
            except Exception as e:
                print(f"✗ API call failed: {e}")
                if attempt < self.max_retries - 1:
                    delay = self.base_delay * (2 ** attempt)
                    print(f"  Retrying in {delay}s...")
                    time.sleep(delay)
        
        print("✗ Failed to extract paper information after all retries")
        return None

def load_papers_database(db_path: Path) -> list:
    """Load existing papers database."""
    if db_path.exists():
        with db_path.open('r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_papers_database(db_path: Path, papers: list):
    """Save papers database with pretty formatting."""
    with db_path.open('w', encoding='utf-8') as f:
        json.dump(papers, f, indent=2, ensure_ascii=False)

def validate_paper_data(paper_data: Dict[str, Any]) -> bool:
    """Validate that paper data has required fields."""
    required_fields = ["id", "title", "authors", "year", "venue", "link"]
    
    for field in required_fields:
        if field not in paper_data:
            print(f"✗ Missing required field: {field}")
            return False
    
    # Check for duplicate ID
    paper_id = paper_data.get("id", "")
    if not paper_id or not isinstance(paper_id, str):
        print("✗ Invalid paper ID")
        return False
    
    return True

def main():
    parser = argparse.ArgumentParser(
        description="Extract paper information using Gemini AI and add to papers database"
    )
    parser.add_argument(
        '--paper_url',
        type=str,
        help='URL of the research paper (arXiv, OpenReview, etc.)'
    )
    parser.add_argument(
        '--db',
        type=Path,
        default=Path(__file__).parent.parent / 'papers.json',
        help='Path to papers database JSON file (default: papers.json in repo root)'
    )
    parser.add_argument(
        '--api-key',
        type=str,
        help='Gemini API key (can also use GEMINI_API_KEY env var)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Extract and display paper info without saving to database'
    )
    
    args = parser.parse_args()
    
    # Get API key
    api_key = args.api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: Gemini API key required. Set GEMINI_API_KEY environment variable or use --api-key")
        sys.exit(1)
    
    # Initialize extractor
    extractor = PaperExtractor(api_key)
    
    # Extract paper information
    print(f"\n{'='*70}")
    print(f"Extracting paper: {args.paper_url}")
    print(f"{'='*70}\n")
    
    paper_data = extractor.extract_paper_info(args.paper_url)
    
    if not paper_data:
        print("\n✗ Failed to extract paper information")
        sys.exit(1)
    
    # Display extracted information
    print(f"\n{'='*70}")
    print("Extracted Paper Information:")
    print(f"{'='*70}")
    print(json.dumps(paper_data, indent=2, ensure_ascii=False))
    print(f"{'='*70}\n")
    
    # Validate
    if not validate_paper_data(paper_data):
        print("✗ Paper data validation failed")
        sys.exit(1)
    
    if args.dry_run:
        print("✓ Dry run complete - paper data not saved")
        return
    
    # Load existing database
    db_path = args.db
    papers = load_papers_database(db_path)
    
    # Check for duplicate ID
    paper_id = paper_data['id']
    existing_ids = [p.get('id') for p in papers]
    
    if paper_id in existing_ids:
        print(f"⚠ Warning: Paper ID '{paper_id}' already exists in database")
        response = input("Overwrite existing entry? (y/N): ").strip().lower()
        if response != 'y':
            print("✗ Cancelled - paper not added to database")
            return
        # Remove existing entry
        papers = [p for p in papers if p.get('id') != paper_id]
        print(f"✓ Removed existing entry for '{paper_id}'")
    
    # Add new paper
    papers.append(paper_data)
    
    # Save database
    save_papers_database(db_path, papers)
    
    print(f"\n✓ Successfully added paper to database: {db_path}")
    print(f"  Paper ID: {paper_id}")
    print(f"  Total papers in database: {len(papers)}")

if __name__ == '__main__':
    main()
