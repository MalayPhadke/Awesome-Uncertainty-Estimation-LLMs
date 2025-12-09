"""Fetchers module for downloading papers from various sources."""

from .base_fetcher import BaseFetcher, FetchedPaper
from .arxiv_fetcher import ArxivFetcher
from .acl_fetcher import ACLFetcher
from .openreview_fetcher import OpenReviewFetcher
from .semantic_scholar import SemanticScholarFetcher
from .generic_fetcher import GenericFetcher

__all__ = [
    "BaseFetcher",
    "FetchedPaper", 
    "ArxivFetcher",
    "ACLFetcher",
    "OpenReviewFetcher",
    "SemanticScholarFetcher",
    "GenericFetcher",
]


def get_fetcher_for_url(url: str) -> BaseFetcher:
    """Get appropriate fetcher for a given URL."""
    fetchers = [
        ArxivFetcher(),
        ACLFetcher(),
        OpenReviewFetcher(),
        SemanticScholarFetcher(),
        GenericFetcher(),  # Fallback - should always be last
    ]
    
    for fetcher in fetchers:
        if fetcher.can_handle(url):
            return fetcher
    
    # Should never reach here since GenericFetcher handles all
    return GenericFetcher()
