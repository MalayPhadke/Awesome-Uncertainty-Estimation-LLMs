"""
Base fetcher class and common utilities for paper fetching.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from pathlib import Path
import tempfile
import requests


@dataclass
class FetchedPaper:
    """Result of fetching a paper."""
    
    # Basic metadata (from API/scraping)
    title: str
    authors: list[str]
    year: int
    venue: str
    abstract: str
    url: str
    
    # PDF info
    pdf_path: Optional[Path] = None  # Local path to downloaded PDF
    pdf_url: Optional[str] = None    # URL to PDF
    
    # Full text (from PDF or HTML)
    full_text: Optional[str] = None
    
    # Additional metadata
    code_url: Optional[str] = None
    doi: Optional[str] = None


class BaseFetcher(ABC):
    """Abstract base class for paper fetchers."""
    
    def __init__(self, temp_dir: Optional[Path] = None):
        """Initialize fetcher with optional temp directory for PDFs."""
        self.temp_dir = temp_dir or Path(tempfile.gettempdir()) / "paper_extractor"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """Check if this fetcher can handle the given URL."""
        pass
    
    @abstractmethod
    def fetch(self, url: str) -> FetchedPaper:
        """Fetch paper metadata and content from URL."""
        pass
    
    def download_pdf(self, pdf_url: str, filename: str) -> Path:
        """Download PDF to temp directory."""
        pdf_path = self.temp_dir / filename
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        response = requests.get(pdf_url, headers=headers, timeout=60)
        response.raise_for_status()
        
        pdf_path.write_bytes(response.content)
        return pdf_path
    
    def cleanup(self):
        """Clean up downloaded files."""
        import shutil
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)
