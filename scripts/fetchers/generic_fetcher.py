"""
Generic fetcher for direct PDF URLs or unknown sources.
Falls back to PDF metadata extraction and Semantic Scholar enrichment.
"""

import re
from typing import Optional
from urllib.parse import urlparse

import requests

from .base_fetcher import BaseFetcher, FetchedPaper


class GenericFetcher(BaseFetcher):
    """Generic fetcher for any URL, fallback for unknown sources."""
    
    def can_handle(self, url: str) -> bool:
        """Generic fetcher can handle any URL as fallback."""
        return True
    
    def fetch(self, url: str) -> FetchedPaper:
        """Fetch paper from generic URL."""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        # Check if it's a direct PDF link
        if url.lower().endswith('.pdf') or '/pdf/' in url.lower():
            return self._fetch_pdf(url, headers)
        
        # Try to fetch as HTML and look for PDF link
        try:
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            # Look for PDF link in page
            pdf_url = self._find_pdf_link(response.text, url)
            if pdf_url:
                return self._fetch_pdf(pdf_url, headers, original_url=url)
        except Exception:
            pass
        
        # Last resort: create minimal entry
        return FetchedPaper(
            title="Unknown Title",
            authors=["Unknown"],
            year=2024,
            venue="Unknown",
            abstract="",
            url=url,
        )
    
    def _fetch_pdf(self, pdf_url: str, headers: dict, original_url: str = None) -> FetchedPaper:
        """Download PDF and extract what metadata we can."""
        # Generate filename from URL
        parsed = urlparse(pdf_url)
        filename = parsed.path.split('/')[-1]
        if not filename.endswith('.pdf'):
            filename = 'paper.pdf'
        
        # Sanitize filename
        filename = re.sub(r'[^\w.-]', '_', filename)
        
        pdf_path = self.download_pdf(pdf_url, filename)
        
        # Try to extract metadata from PDF
        title = "Unknown Title"
        authors = []
        year = 2024
        
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(pdf_path)
            metadata = doc.metadata
            
            if metadata.get('title'):
                title = metadata['title']
            if metadata.get('author'):
                # Authors might be comma or semicolon separated
                author_str = metadata['author']
                authors = [a.strip() for a in re.split(r'[;,]', author_str) if a.strip()]
            if metadata.get('creationDate'):
                year_match = re.search(r'D:(\d{4})', metadata['creationDate'])
                if year_match:
                    year = int(year_match.group(1))
            
            doc.close()
        except Exception:
            pass
        
        if not authors:
            authors = ["Unknown"]
        
        return FetchedPaper(
            title=title,
            authors=authors,
            year=year,
            venue="Unknown",
            abstract="",
            url=original_url or pdf_url,
            pdf_path=pdf_path,
            pdf_url=pdf_url,
        )
    
    def _find_pdf_link(self, html: str, base_url: str) -> Optional[str]:
        """Try to find PDF link in HTML content."""
        from bs4 import BeautifulSoup
        from urllib.parse import urljoin
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Look for common PDF link patterns
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text().lower()
            
            if href.endswith('.pdf') or '/pdf/' in href or 'pdf' in text:
                return urljoin(base_url, href)
        
        return None
