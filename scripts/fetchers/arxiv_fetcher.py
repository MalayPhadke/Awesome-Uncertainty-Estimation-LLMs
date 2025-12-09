"""
arXiv paper fetcher.
Handles arXiv URLs in various formats: abs/, pdf/, html/
Uses arxiv Python library for metadata and downloads PDF for full text.
"""

import re
from typing import Optional
from pathlib import Path

import arxiv

from .base_fetcher import BaseFetcher, FetchedPaper


class ArxivFetcher(BaseFetcher):
    """Fetcher for arXiv papers."""
    
    # Regex patterns to extract arXiv ID from various URL formats
    ARXIV_PATTERNS = [
        # https://arxiv.org/abs/2406.11675
        # https://arxiv.org/abs/2406.11675v2
        r'arxiv\.org/abs/(\d+\.\d+(?:v\d+)?)',
        # https://arxiv.org/pdf/2406.11675
        # https://arxiv.org/pdf/2406.11675.pdf
        r'arxiv\.org/pdf/(\d+\.\d+(?:v\d+)?)',
        # https://arxiv.org/html/2406.11675v1
        r'arxiv\.org/html/(\d+\.\d+(?:v\d+)?)',
        # Old-style: arxiv.org/abs/cs/0123456
        r'arxiv\.org/(?:abs|pdf|html)/([a-z-]+/\d+(?:v\d+)?)',
        # Just the ID: 2406.11675
        r'^(\d{4}\.\d{4,5}(?:v\d+)?)$',
    ]
    
    def can_handle(self, url: str) -> bool:
        """Check if URL is an arXiv URL."""
        return 'arxiv.org' in url.lower() or self._extract_arxiv_id(url) is not None
    
    def _extract_arxiv_id(self, url: str) -> Optional[str]:
        """Extract arXiv ID from URL."""
        url = url.strip()
        
        for pattern in self.ARXIV_PATTERNS:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                arxiv_id = match.group(1)
                # Remove .pdf extension if present
                arxiv_id = arxiv_id.replace('.pdf', '')
                return arxiv_id
        
        return None
    
    def fetch(self, url: str) -> FetchedPaper:
        """Fetch paper from arXiv."""
        arxiv_id = self._extract_arxiv_id(url)
        if not arxiv_id:
            raise ValueError(f"Could not extract arXiv ID from URL: {url}")
        
        # Use arxiv library to fetch metadata
        client = arxiv.Client()
        search = arxiv.Search(id_list=[arxiv_id])
        
        results = list(client.results(search))
        if not results:
            raise ValueError(f"No paper found for arXiv ID: {arxiv_id}")
        
        paper = results[0]
        
        # Extract year from published date
        year = paper.published.year
        
        # Determine venue (arXiv or published venue if available)
        venue = "arXiv"
        if paper.journal_ref:
            venue = paper.journal_ref
        elif paper.comment and any(conf in paper.comment.lower() for conf in 
            ['neurips', 'nips', 'icml', 'iclr', 'aaai', 'acl', 'emnlp', 'naacl', 'cvpr', 'iccv', 'eccv']):
            # Try to extract conference from comment
            venue = paper.comment.split('\n')[0][:100]  # First line, limited length
        
        # Download PDF
        pdf_filename = f"{arxiv_id.replace('/', '_')}.pdf"
        pdf_path = self.download_pdf(paper.pdf_url, pdf_filename)
        
        # Look for code URL in abstract or comment
        code_url = self._find_code_url(paper.summary, paper.comment)
        
        return FetchedPaper(
            title=paper.title.replace('\n', ' ').strip(),
            authors=[author.name for author in paper.authors],
            year=year,
            venue=venue,
            abstract=paper.summary.replace('\n', ' ').strip(),
            url=f"https://arxiv.org/abs/{arxiv_id}",
            pdf_path=pdf_path,
            pdf_url=paper.pdf_url,
            code_url=code_url,
            doi=paper.doi,
        )
    
    def _find_code_url(self, abstract: str, comment: Optional[str]) -> Optional[str]:
        """Try to find GitHub/code URL in abstract or comment."""
        text = f"{abstract or ''} {comment or ''}"
        
        # Common patterns for code URLs
        patterns = [
            r'github\.com/[\w-]+/[\w.-]+',
            r'gitlab\.com/[\w-]+/[\w.-]+',
            r'huggingface\.co/[\w-]+/[\w.-]+',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                url = match.group(0)
                if not url.startswith('http'):
                    url = 'https://' + url
                return url
        
        return None
