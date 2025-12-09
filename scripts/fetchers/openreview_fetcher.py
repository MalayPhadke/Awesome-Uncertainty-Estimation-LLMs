"""
OpenReview paper fetcher.
Handles URLs from openreview.net
"""

import re
from typing import Optional

import requests

from .base_fetcher import BaseFetcher, FetchedPaper


class OpenReviewFetcher(BaseFetcher):
    """Fetcher for OpenReview papers."""
    
    API_BASE = "https://api.openreview.net"
    
    def can_handle(self, url: str) -> bool:
        """Check if URL is an OpenReview URL."""
        return 'openreview.net' in url.lower()
    
    def _extract_forum_id(self, url: str) -> Optional[str]:
        """Extract forum/paper ID from OpenReview URL."""
        # https://openreview.net/forum?id=ABC123
        # https://openreview.net/pdf?id=ABC123
        match = re.search(r'openreview\.net/(?:forum|pdf)\?id=([^&]+)', url)
        if match:
            return match.group(1)
        return None
    
    def fetch(self, url: str) -> FetchedPaper:
        """Fetch paper from OpenReview."""
        forum_id = self._extract_forum_id(url)
        if not forum_id:
            raise ValueError(f"Could not extract OpenReview forum ID from URL: {url}")
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        # Try API v1 first
        try:
            return self._fetch_v1(forum_id, headers)
        except Exception as e1:
            # Try API v2
            try:
                return self._fetch_v2(forum_id, headers)
            except Exception as e2:
                raise ValueError(f"Failed to fetch from OpenReview (v1: {e1}, v2: {e2})")

    def _fetch_v1(self, forum_id: str, headers: dict) -> FetchedPaper:
        api_url = f"https://api.openreview.net/notes?id={forum_id}"
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        if not data.get('notes'):
            raise ValueError("No notes found in v1 API")
            
        note = data['notes'][0]
        content = note.get('content', {})
        
        return self._parse_note(note, content, forum_id, headers, version=1)

    def _fetch_v2(self, forum_id: str, headers: dict) -> FetchedPaper:
        api_url = f"https://api2.openreview.net/notes?id={forum_id}"
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        if not data.get('notes'):
            raise ValueError("No notes found in v2 API")
            
        note = data['notes'][0]
        content = note.get('content', {})
        
        return self._parse_note(note, content, forum_id, headers, version=2)

    def _parse_note(self, note: dict, content: dict, forum_id: str, headers: dict, version: int) -> FetchedPaper:
        # Extract basic metadata
        title = self._get_content_value(content, 'title', 'Unknown Title')
        
        # Authors
        authors = self._get_content_value(content, 'authors', [])
        if isinstance(authors, str):
            authors = [a.strip() for a in authors.split(',')]
        
        abstract = self._get_content_value(content, 'abstract', '')
        
        # Venue
        venue = "OpenReview"
        if version == 1:
            invitation = note.get('invitation', '')
            if invitation:
                venue_match = re.search(r'(ICLR|NeurIPS|ICML|AAAI|NIPS)\.cc/(\d{4})', invitation)
                if venue_match:
                    venue = f"{venue_match.group(1)} {venue_match.group(2)}"
            venueid = note.get('venueid', '')
            if venueid and venue == "OpenReview":
                venue = venueid.split('/')[0] if '/' in venueid else venueid
        else:
            # v2 venue logic
            venueid = note.get('venueid', '')
            if venueid:
                parts = venueid.split('/')
                if len(parts) > 1:
                    venue = f"{parts[0]} {parts[1]}"
                else:
                    venue = venueid

        # Year
        year = 2024
        year_match = re.search(r'20\d{2}', venue)
        if year_match:
            year = int(year_match.group(0))
        
        # PDF URL
        pdf_url = f"https://openreview.net/pdf?id={forum_id}"
        pdf_path = self.download_pdf(pdf_url, f"{forum_id}.pdf")
        
        # Code URL
        code_url = self._get_content_value(content, 'code', None)
        if not code_url:
            code_url = self._get_content_value(content, 'github', None)
        if not code_url:
            code_url = self._find_code_in_text(abstract)
            
        return FetchedPaper(
            title=title.replace('\n', ' ').strip() if isinstance(title, str) else str(title),
            authors=authors if isinstance(authors, list) else [str(a) for a in authors],
            year=year,
            venue=venue,
            abstract=abstract.replace('\n', ' ').strip() if isinstance(abstract, str) else str(abstract),
            url=f"https://openreview.net/forum?id={forum_id}",
            pdf_path=pdf_path,
            pdf_url=pdf_url,
            code_url=code_url,
        )
    
    def _get_content_value(self, content: dict, key: str, default):
        """Get value from content dict, handling nested structure."""
        value = content.get(key, default)
        if isinstance(value, dict) and 'value' in value:
            return value['value']
        return value if value else default
    
    def _find_code_in_text(self, text: str) -> Optional[str]:
        """Find GitHub URL in text."""
        if not text:
            return None
        match = re.search(r'github\.com/[\w-]+/[\w.-]+', text, re.IGNORECASE)
        if match:
            return 'https://' + match.group(0)
        return None
