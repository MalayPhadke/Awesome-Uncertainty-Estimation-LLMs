"""
Semantic Scholar API fetcher.
Can be used as primary fetcher or for metadata enrichment.
"""

import re
from typing import Optional
from urllib.parse import quote

import requests

from .base_fetcher import BaseFetcher, FetchedPaper


class SemanticScholarFetcher(BaseFetcher):
    """Fetcher using Semantic Scholar API."""
    
    API_BASE = "https://api.semanticscholar.org/graph/v1"
    
    def can_handle(self, url: str) -> bool:
        """Check if URL is a Semantic Scholar URL."""
        return 'semanticscholar.org' in url.lower()
    
    def _extract_paper_id(self, url: str) -> Optional[str]:
        """Extract paper ID from Semantic Scholar URL."""
        # https://www.semanticscholar.org/paper/Title.../abc123
        match = re.search(r'semanticscholar\.org/paper/[^/]+/([a-f0-9]+)', url)
        if match:
            return match.group(1)
        return None
    
    def fetch(self, url: str) -> FetchedPaper:
        """Fetch paper from Semantic Scholar."""
        paper_id = self._extract_paper_id(url)
        if not paper_id:
            raise ValueError(f"Could not extract Semantic Scholar paper ID from URL: {url}")
        
        return self._fetch_by_id(paper_id, url)
    
    def fetch_by_arxiv_id(self, arxiv_id: str) -> Optional[FetchedPaper]:
        """Fetch paper metadata by arXiv ID. Useful for enrichment."""
        return self._fetch_by_id(f"ARXIV:{arxiv_id}")
    
    def fetch_by_doi(self, doi: str) -> Optional[FetchedPaper]:
        """Fetch paper metadata by DOI."""
        return self._fetch_by_id(f"DOI:{doi}")
    
    def _fetch_by_id(self, paper_id: str, original_url: str = None) -> FetchedPaper:
        """Fetch paper by Semantic Scholar ID or external ID."""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        fields = "title,authors,year,venue,abstract,openAccessPdf,externalIds,url"
        api_url = f"{self.API_BASE}/paper/{paper_id}?fields={fields}"
        
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        # Extract authors
        authors = []
        for author in data.get('authors', []):
            if author.get('name'):
                authors.append(author['name'])
        
        # Get PDF URL if available
        pdf_url = None
        pdf_path = None
        open_access = data.get('openAccessPdf')
        if open_access and open_access.get('url'):
            pdf_url = open_access['url']
            try:
                pdf_path = self.download_pdf(pdf_url, f"s2_{paper_id.replace(':', '_')}.pdf")
            except Exception:
                pass  # PDF download failed, continue without it
        
        # Get external IDs for reference
        external_ids = data.get('externalIds', {})
        doi = external_ids.get('DOI')
        
        paper_url = original_url or data.get('url', f"https://www.semanticscholar.org/paper/{paper_id}")
        
        return FetchedPaper(
            title=data.get('title', 'Unknown Title'),
            authors=authors,
            year=data.get('year', 2024),
            venue=data.get('venue', 'Unknown'),
            abstract=data.get('abstract', ''),
            url=paper_url,
            pdf_path=pdf_path,
            pdf_url=pdf_url,
            doi=doi,
        )
    
    def search_paper(self, query: str) -> Optional[FetchedPaper]:
        """Search for a paper by title or query."""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        fields = "title,authors,year,venue,abstract,openAccessPdf,externalIds,url"
        api_url = f"{self.API_BASE}/paper/search?query={quote(query)}&limit=1&fields={fields}"
        
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        if not data.get('data'):
            return None
        
        paper_data = data['data'][0]
        paper_id = paper_data.get('paperId')
        
        return self._fetch_by_id(paper_id)
