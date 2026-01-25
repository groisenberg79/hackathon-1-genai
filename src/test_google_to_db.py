from google_books import search_google_books
from books import upsert_book

def normalize_published_date(raw: str | None) -> str:
    """
    Google Books can return: YYYY, YYYY-MM, or YYYY-MM-DD.
    Your DB needs a DATE, so we normalize:
      YYYY      -> YYYY-01-01
      YYYY-MM   -> YYYY-MM-01
      YYYY-MM-DD-> YYYY-MM-DD
    """
    if not raw:
        return "1900-01-01"
    raw = raw.strip()
    if len(raw) == 4 and raw.isdigit():
        return f"{raw}-01-01"
    if len(raw) == 7 and raw[4] == "-":
        return f"{raw}-01"
    if len(raw) == 10 and raw[4] == "-" and raw[7] == "-":
        return raw
    return "1900-01-01"

results = search_google_books("The Pragmatic Programmer", max_results=3)

# pick the first result (you can change index 0/1/2)
r = results[0]

book_id = upsert_book(
    title=r["title"],
    publication_date=normalize_published_date(r.get("publishedDate")),
    publisher_name=r.get("publisher") or "Unknown Publisher",
    isbn=r.get("isbn"),
    google_volume_id=r.get("google_volume_id"),
    thumbnail_url=r.get("thumbnail_url"),
    description=r.get("description"),
    authors=r.get("authors") or [],
    genres=[],  # keep empty for now
)

print("Inserted/updated book_id:", book_id)
print("Saved google_volume_id:", r.get("google_volume_id"))
print("Saved ISBN:", r.get("isbn"))