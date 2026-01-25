# src/loans.py
from __future__ import annotations

from typing import Optional, Tuple

from db import run_select_one


def checkout_book(patron_id: int, book_id: int) -> Optional[Tuple[int, int]]:
    """
    Create a new *current* loan (return_date IS NULL) for the given patron and book.

    Returns:
        (loan_id, copy_id) if a copy was available and the loan was created.
        None if no available copy exists for that book.
    """
    sql = """
    WITH available AS (
        SELECT bc.copy_id
        FROM book_copies bc
        LEFT JOIN loans l
            ON l.copy_id = bc.copy_id
           AND l.return_date IS NULL
        WHERE bc.book_id = %s
          AND l.copy_id IS NULL
        ORDER BY bc.copy_id
        LIMIT 1
    ),
    inserted AS (
        INSERT INTO loans (borrower_id, copy_id)
        SELECT %s, copy_id
        FROM available
        RETURNING loan_id, copy_id
    )
    SELECT loan_id, copy_id
    FROM inserted;
    """
    row = run_select_one(sql, (book_id, patron_id))
    return row  # None if no available copy


def checkin_copy(copy_id: int) -> Optional[Tuple[int, int]]:
    """
    Return (check in) the active loan for a specific copy by setting return_date.

    Returns:
        (loan_id, borrower_id) if an active loan existed and was checked in.
        None if there was no active loan for that copy.
    """
    sql = """
    UPDATE loans
    SET return_date = CURRENT_TIMESTAMP
    WHERE copy_id = %s
      AND return_date IS NULL
    RETURNING loan_id, borrower_id;
    """
    return run_select_one(sql, (copy_id,))