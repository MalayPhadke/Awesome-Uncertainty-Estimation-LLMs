"""
ACL Anthology paper fetcher.
Handles URLs from aclanthology.org
"""

import re
from typing import Optional

import requests
from bs4 import BeautifulSoup

from .base_fetcher import BaseFetcher, FetchedPaper


class ACLFetcher(BaseFetcher):
    """Fetcher for ACL Anthology papers."""
    
    def can_handle(self, url: str) -> bool:
        """Check if URL is an ACL Anthology URL."""
        return 'aclanthology.org' in url.lower()
    
    def _extract_paper_id(self, url: str) -> Optional[str]:
        """Extract paper ID from ACL URL."""
        # https://aclanthology.org/2025.naacl-long.113/
        # https://aclanthology.org/2025.naacl-long.113.pdf
        match = re.search(r'aclanthology\.org/([^/]+?)(?:\.pdf)?(?:/)?$', url)
        if match:
            return match.group(1)
        return None
    
    def fetch(self, url: str) -> FetchedPaper:
        """Fetch paper from ACL Anthology."""
        paper_id = self._extract_paper_id(url)
        if not paper_id:
            raise ValueError(f"Could not extract ACL paper ID from URL: {url}")
        
        # Construct the main page URL
        page_url = f"https://aclanthology.org/{paper_id}/"
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        response = requests.get(page_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract title
        title_elem = soup.select_one('h2#title span.lead')
        if not title_elem:
            title_elem = soup.select_one('h2#title')
        title = title_elem.get_text(strip=True) if title_elem else "Unknown Title"
        
        # Extract authors
        authors = []
        author_elems = soup.select('p.lead a[href*="/people/"]')
        for elem in author_elems:
            authors.append(elem.get_text(strip=True))
        
        # Extract year and venue from the page
        year = 2024  # Default
        venue = "ACL"
        
        # Try to extract from citation
        cite_elem = soup.select_one('span.acl-paper-link-block cite')
        if cite_elem:
            cite_text = cite_elem.get_text()
            # Extract year (4-digit number after comma/space near end)
            year_match = re.search(r'\b(20\d{2})\b', cite_text)
            if year_match:
                year = int(year_match.group(1))
            
            # Extract venue (usually in Proceedings of...)
            venue_match = re.search(r'Proceedings of(?: the)?\s+([^,]+)', cite_text)
            if venue_match:
                venue = venue_match.group(1).strip()
        
        # Try to get year from paper ID (e.g., 2025.naacl-long.113)
        id_year_match = re.match(r'(\d{4})\.', paper_id)
        if id_year_match:
            year = int(id_year_match.group(1))
        
        # Extract abstract
        abstract = ""
        abstract_elem = soup.select_one('div.card-body span.d-block')
        if abstract_elem:
            abstract = abstract_elem.get_text(strip=True)
        
        # Get PDF URL
        pdf_url = f"https://aclanthology.org/{paper_id}.pdf"
        pdf_path = self.download_pdf(pdf_url, f"{paper_id}.pdf")
        
        # Look for code URL
        code_url = None
        code_links = soup.select('a[href*="github.com"]')
        if code_links:
            code_url = code_links[0].get('href')
        
        return FetchedPaper(
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            abstract=abstract,
            url=page_url,
            pdf_path=pdf_path,
            pdf_url=pdf_url,
            code_url=code_url,
        )
