#!/usr/bin/env python3
"""
Research Paper Context Extractor

Extracts structured metadata from research papers using Gemini LLM.
Supports arXiv, ACL Anthology, OpenReview, Semantic Scholar, and generic PDF URLs.

Usage:
    python extract_paper.py <paper_url>
    python extract_paper.py <paper_url> --output paper.json
    python extract_paper.py <paper_url> --verbose
"""

import argparse
import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from fetchers import get_fetcher_for_url, FetchedPaper
from parsers import extract_text_from_pdf, get_key_content
from extraction import GeminiExtractor, PaperMetadata


def extract_paper(url: str, verbose: bool = False) -> PaperMetadata:
    """
    Extract structured metadata from a paper URL.
    
    Args:
        url: Paper URL (arXiv, ACL, OpenReview, etc.)
        verbose: Print progress information
    
    Returns:
        PaperMetadata with extracted fields
    """
    # Step 1: Fetch paper
    if verbose:
        print(f"Fetching paper from: {url}")
    
    fetcher = get_fetcher_for_url(url)
    if verbose:
        print(f"Using fetcher: {fetcher.__class__.__name__}")
    
    try:
        paper = fetcher.fetch(url)
    except Exception as e:
        if verbose:
            print(f"Fetcher {fetcher.__class__.__name__} failed: {e}")
            print("Falling back to GenericFetcher...")
        
        from fetchers.generic_fetcher import GenericFetcher
        fetcher = GenericFetcher()
        paper = fetcher.fetch(url)
    
    if verbose:
        print(f"Title: {paper.title}")
        print(f"Authors: {', '.join(paper.authors[:3])}{'...' if len(paper.authors) > 3 else ''}")
        print(f"Year: {paper.year}")
        print(f"Venue: {paper.venue}")
    
    # Step 2: Extract text from PDF if available
    full_text = ""
    if paper.pdf_path and paper.pdf_path.exists():
        if verbose:
            print(f"Extracting text from PDF: {paper.pdf_path}")
        
        try:
            raw_text = extract_text_from_pdf(paper.pdf_path)
            full_text = get_key_content(raw_text, max_chars=60000)
            
            if verbose:
                print(f"Extracted {len(full_text)} characters of text")
        except Exception as e:
            if verbose:
                print(f"Warning: PDF extraction failed: {e}")
            full_text = paper.abstract or ""
    else:
        full_text = paper.abstract or ""
        if verbose:
            print("No PDF available, using abstract only")
    
    # Step 3: Extract metadata using Gemini
    if verbose:
        print("Extracting metadata using Gemini...")
    
    extractor = GeminiExtractor()
    
    metadata = extractor.extract(
        title=paper.title,
        authors=paper.authors,
        year=paper.year,
        venue=paper.venue,
        abstract=paper.abstract,
        full_text=full_text,
        url=paper.url,
        code_url=paper.code_url,
    )
    
    # Cleanup temp files
    try:
        fetcher.cleanup()
    except Exception:
        pass
    
    return metadata


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured metadata from research papers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python extract_paper.py https://arxiv.org/abs/2406.11675
    python extract_paper.py https://aclanthology.org/2025.naacl-long.113/
    python extract_paper.py https://openreview.net/forum?id=ABC123 --output paper.json
        """
    )
    parser.add_argument("url", help="Paper URL to extract metadata from")
    parser.add_argument(
        "-o", "--output",
        help="Output JSON file path (default: print to stdout)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print progress information"
    )
    
    args = parser.parse_args()
    
    try:
        metadata = extract_paper(args.url, verbose=True)
        
        # Output
        json_output = json.dumps(metadata.to_dict(), indent=2, ensure_ascii=False)
        
        if args.output:
            output_path = Path(args.output)
            output_path.write_text(json_output, encoding="utf-8")
            if args.verbose:
                print(f"\nSaved to: {output_path}")
        else:
            print(json_output)
            
        # Add to database if requested
        if args.add_to_db:
            # Validate metadata before adding
            if metadata.title == "Unknown Title" or (len(metadata.authors) == 1 and metadata.authors[0] == "Unknown"):
                print("\nSkipping database update: Extraction failed (Unknown Title/Authors)")
                return 1

            db_path = Path(__file__).parent.parent / "papers.json"
        if args.verbose:
            print(f"\nAppending to database: {db_path}")
        
        if db_path.exists():
            try:
                db_data = json.loads(db_path.read_text(encoding="utf-8"))
                if not isinstance(db_data, list):
                    db_data = []
            except json.JSONDecodeError:
                db_data = []
        else:
            db_data = []
        
        # Check if paper already exists (by ID or Link)
        existing_idx = -1
        for i, p in enumerate(db_data):
            if p.get("id") == metadata.id or p.get("link") == metadata.link:
                existing_idx = i
                break
        
        if existing_idx >= 0:
            if args.verbose:
                print(f"Updating existing paper: {metadata.id}")
            db_data[existing_idx] = metadata.to_dict()
        else:
            if args.verbose:
                print(f"Adding new paper: {metadata.id}")
            db_data.append(metadata.to_dict())
        
        # Sort by year (descending) then title
        db_data.sort(key=lambda x: (-x.get("year", 0), x.get("title", "")))
        
        db_path.write_text(json.dumps(db_data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Successfully updated papers.json with {metadata.id}")
        
        return 0
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        return 130
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
