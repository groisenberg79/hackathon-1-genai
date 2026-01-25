from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv

load_dotenv()

GOOGLE_BOOKS_BASE = "https://www.googleapis.com/books/v1/volumes"

def _pick_isbn(volume_info: Dict[str, Any]) -> Optional[str]:
    ids = volume_info.get("industryIdentifiers") or []
    # prefer ISBN_13, else ISBN_10
    for x in ids:
        if x.get("type") == "ISBN_13":
            return x.get("identifier")
    for x in ids:
        if x.get("type") == "ISBN_10":
            return x.get("identifier")
    return None


def search_google_books(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """
    Minimal Google Books search.

    Returns a list of dicts:
      {
        "google_volume_id": str,
        "title": str,
        "authors": [str],
        "publisher": str|None,
        "publishedDate": str|None,   # can be YYYY, YYYY-MM, or YYYY-MM-DD
        "isbn": str|None,
        "thumbnail_url": str|None,
        "description": str|None,
      }
    """
    params = {"q": query, "maxResults": max_results}
    api_key = os.getenv("GOOGLE_BOOKS_API_KEY")
    if api_key:
        params["key"] = api_key

    r = requests.get(GOOGLE_BOOKS_BASE, params=params, timeout=15)
    r.raise_for_status()
    data = r.json()

    results: List[Dict[str, Any]] = []
    for item in (data.get("items") or []):
        vi = item.get("volumeInfo") or {}
        img = vi.get("imageLinks") or {}

        results.append(
            {
                "google_volume_id": item.get("id"),
                "title": vi.get("title") or "Untitled",
                "authors": vi.get("authors") or [],
                "publisher": vi.get("publisher"),
                "publishedDate": vi.get("publishedDate"),
                "isbn": _pick_isbn(vi),
                "thumbnail_url": img.get("thumbnail") or img.get("smallThumbnail"),
                "description": vi.get("description"),
            }
        )
    return results