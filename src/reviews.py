
from __future__ import annotations

from typing import List, Optional

from db import run_select_one, run_select_all, run_execute


def upsert_review(patron_id: int, book_id: int, rating: int, review_text: str) -> None:
    """
    Insert a new review or overwrite the existing one for (patron_id, book_id).
    Also updates updated_at on overwrite.
    """
    sql = """
    INSERT INTO reviews (patron_id, book_id, review, rating)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (patron_id, book_id) DO UPDATE SET
      review = EXCLUDED.review,
      rating = EXCLUDED.rating,
      updated_at = CURRENT_TIMESTAMP;
    """
    run_execute(sql, (patron_id, book_id, review_text, rating))


def list_reviews_for_book(book_id: int, limit: int = 50) -> List[tuple]:
    """
    List reviews for a given book, most recently updated first.

    Returns rows:
      (patron_id, rating, review, created_at, updated_at)
    """
    sql = """
    SELECT patron_id, rating, review, created_at, updated_at
    FROM reviews
    WHERE book_id = %s
    ORDER BY updated_at DESC
    LIMIT %s;
    """
    return run_select_all(sql, (book_id, limit))


def get_avg_rating_for_book(book_id: int) -> Optional[float]:
    """
    Returns average rating for a book as a float, or None if there are no reviews.
    """
    sql = """
    SELECT AVG(rating)::float
    FROM reviews
    WHERE book_id = %s;
    """
    row = run_select_one(sql, (book_id,))
    return row[0] if row and row[0] is not None else None