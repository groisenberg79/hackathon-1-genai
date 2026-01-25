

# src/books.py
from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple, Dict, Any

from db import run_select_one, run_select_all, run_execute


# ----------------------------
# Read / browse (patron-facing)
# ----------------------------

def search_local_books(search_text: str, limit: int = 20) -> List[tuple]:
    """
    Search local catalog by title, ISBN, or author name.
    Returns rows: (book_id, title, isbn, publication_date, publisher)
    """
    q = f"%{search_text.strip()}%"
    sql = """
    SELECT DISTINCT
        b.book_id,
        b.title,
        b.isbn,
        b.publication_date,
        p.publisher
    FROM books b
    JOIN publishers p ON p.publisher_id = b.publisher_id
    LEFT JOIN book_authors ba ON ba.book_id = b.book_id
    LEFT JOIN authors a ON a.author_id = ba.author_id
    WHERE b.title ILIKE %s
       OR b.isbn ILIKE %s
       OR (a.first_name || ' ' || a.last_name) ILIKE %s
    ORDER BY b.title
    LIMIT %s;
    """
    return run_select_all(sql, (q, q, q, limit))


def get_book_availability(book_id: int) -> tuple:
    """
    Returns: (total_copies, loaned_copies, available_copies)
    """
    sql = """
    SELECT
        COUNT(bc.copy_id) AS total_copies,
        COUNT(l.copy_id)  AS loaned_copies,
        COUNT(bc.copy_id) - COUNT(l.copy_id) AS available_copies
    FROM book_copies bc
    LEFT JOIN loans l
      ON l.copy_id = bc.copy_id
     AND l.return_date IS NULL
    WHERE bc.book_id = %s;
    """
    row = run_select_one(sql, (book_id,))
    # row is a tuple of counts; if book has no copies yet, counts will be 0
    return row if row is not None else (0, 0, 0)


def get_book_avg_rating(book_id: int) -> Optional[float]:
    """
    Returns average rating as float (or None if no reviews).
    """
    sql = """
    SELECT AVG(rating)::float
    FROM reviews
    WHERE book_id = %s;
    """
    row = run_select_one(sql, (book_id,))
    return row[0] if row else None


def get_book_details(book_id: int) -> Optional[tuple]:
    """
    Returns a single row with:
      (book_id, title, isbn, publication_date, publisher, google_volume_id, thumbnail_url, description,
       authors_csv, genres_csv, avg_rating)
    """
    sql = """
    SELECT
      b.book_id,
      b.title,
      b.isbn,
      b.publication_date,
      p.publisher,
      b.google_volume_id,
      b.thumbnail_url,
      b.description,
      a.authors_csv,
      g.genres_csv,
      r.avg_rating
    FROM books b
    JOIN publishers p ON p.publisher_id = b.publisher_id

    LEFT JOIN (
      SELECT
        ba.book_id,
        STRING_AGG(au.first_name || CASE WHEN au.first_name = '' THEN '' ELSE ' ' END || au.last_name,
                   ', ' ORDER BY ba.author_order) AS authors_csv
      FROM book_authors ba
      JOIN authors au ON au.author_id = ba.author_id
      GROUP BY ba.book_id
    ) a ON a.book_id = b.book_id

    LEFT JOIN (
      SELECT
        bg.book_id,
        STRING_AGG(ge.genre_name, ', ' ORDER BY ge.genre_name) AS genres_csv
      FROM book_genres bg
      JOIN genres ge ON ge.genre_id = bg.genre_id
      GROUP BY bg.book_id
    ) g ON g.book_id = b.book_id

    LEFT JOIN (
      SELECT book_id, AVG(rating)::float AS avg_rating
      FROM reviews
      GROUP BY book_id
    ) r ON r.book_id = b.book_id

    WHERE b.book_id = %s;
    """
    return run_select_one(sql, (book_id,))


# ----------------------------
# Write (librarian-facing)
# ----------------------------

def add_copies(book_id: int, count: int) -> int:
    """
    Adds `count` new physical copies for the given book_id.
    Returns how many were inserted.
    """
    if count <= 0:
        return 0
    sql = """
    INSERT INTO book_copies (book_id)
    SELECT %s
    FROM generate_series(1, %s);
    """
    run_execute(sql, (book_id, count))
    return count


def _get_or_create_publisher_id(publisher_name: str) -> int:
    name = (publisher_name or "Unknown Publisher").strip()
    row = run_select_one(
        """
        INSERT INTO publishers (publisher)
        VALUES (%s)
        ON CONFLICT (publisher) DO UPDATE
          SET publisher = EXCLUDED.publisher
        RETURNING publisher_id;
        """,
        (name,),
    )
    return row[0]


def _get_or_create_genre_id(genre_name: str) -> int:
    g = (genre_name or "").strip()
    if not g:
        raise ValueError("genre_name must be non-empty")
    row = run_select_one(
        """
        INSERT INTO genres (genre_name)
        VALUES (%s)
        ON CONFLICT (genre_name) DO UPDATE
          SET genre_name = EXCLUDED.genre_name
        RETURNING genre_id;
        """,
        (g,),
    )
    return row[0]


def _split_author_name(full: str) -> Tuple[str, str]:
    full = (full or "").strip()
    if not full:
        return ("", "Unknown")
    parts = full.split()
    if len(parts) == 1:
        return ("", parts[0])
    return (" ".join(parts[:-1]), parts[-1])


def _get_or_create_author_id(full_name: str) -> int:
    first, last = _split_author_name(full_name)
    row = run_select_one(
        """
        INSERT INTO authors (first_name, last_name)
        VALUES (%s, %s)
        ON CONFLICT DO NOTHING
        RETURNING author_id;
        """,
        (first, last),
    )
    if row:
        return row[0]
    # Fetch existing
    row = run_select_one(
        """
        SELECT author_id
        FROM authors
        WHERE first_name = %s AND last_name = %s
        ORDER BY author_id
        LIMIT 1;
        """,
        (first, last),
    )
    return row[0]


def upsert_book(
    *,
    title: str,
    publication_date: str,  # 'YYYY-MM-DD' (or a date object you stringify)
    publisher_name: str,
    isbn: Optional[str] = None,
    google_volume_id: Optional[str] = None,
    thumbnail_url: Optional[str] = None,
    description: Optional[str] = None,
    authors: Sequence[str] = (),
    genres: Sequence[str] = (),
) -> int:
    """
    Insert or update a book record and attach authors/genres.

    Returns: book_id

    Notes:
    - Requires at least one identifier: isbn OR google_volume_id (your DB CHECK enforces this).
    - Uses google_volume_id as the preferred upsert key when present; otherwise uses isbn.
    """
    publisher_id = _get_or_create_publisher_id(publisher_name)

    # Choose conflict target
    if google_volume_id:
        conflict_target = "google_volume_id"
        conflict_value = google_volume_id
    elif isbn:
        conflict_target = "isbn"
        conflict_value = isbn
    else:
        raise ValueError("Must provide isbn or google_volume_id")

    # Upsert book
    sql = f"""
    INSERT INTO books (
        title, isbn, publication_date, publisher_id,
        google_volume_id, thumbnail_url, description
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT ({conflict_target}) DO UPDATE SET
        title = EXCLUDED.title,
        publication_date = EXCLUDED.publication_date,
        publisher_id = EXCLUDED.publisher_id,
        isbn = COALESCE(books.isbn, EXCLUDED.isbn),
        google_volume_id = COALESCE(books.google_volume_id, EXCLUDED.google_volume_id),
        thumbnail_url = COALESCE(books.thumbnail_url, EXCLUDED.thumbnail_url),
        description = COALESCE(books.description, EXCLUDED.description)
    RETURNING book_id;
    """
    row = run_select_one(
        sql,
        (title, isbn, publication_date, publisher_id, google_volume_id, thumbnail_url, description),
    )
    book_id = row[0]

    # Attach authors (order matters)
    for idx, name in enumerate(authors, start=1):
        author_id = _get_or_create_author_id(name)
        run_execute(
            """
            INSERT INTO book_authors (book_id, author_id, author_order)
            VALUES (%s, %s, %s)
            ON CONFLICT (book_id, author_id) DO NOTHING;
            """,
            (book_id, author_id, idx),
        )

    # Attach genres
    for g in genres:
        genre_id = _get_or_create_genre_id(g)
        run_execute(
            """
            INSERT INTO book_genres (book_id, genre_id)
            VALUES (%s, %s)
            ON CONFLICT (book_id, genre_id) DO NOTHING;
            """,
            (book_id, genre_id),
        )

    return book_id