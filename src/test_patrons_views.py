# src/test_patrons_views.py
from db import run_select_one, run_execute
from patrons import (
    get_patron_by_email,
    create_patron,
    get_patron_current_loans,
    get_patron_loan_history,
    get_patron_reviews,
)


def main():
    print("\n=== Setting up minimal fixture data ===")

    # 1) Publisher (UPSERT, always returns id)
    publisher_name = "Test Publisher"
    publisher_id = run_select_one(
        """
        INSERT INTO publishers (publisher)
        VALUES (%s)
        ON CONFLICT (publisher) DO UPDATE
          SET publisher = EXCLUDED.publisher
        RETURNING publisher_id;
        """,
        (publisher_name,),
    )[0]
    print("publisher_id:", publisher_id)

    assert run_select_one(
        "SELECT 1 FROM publishers WHERE publisher_id = %s;",
        (publisher_id,),
    ) == (1,)

    # 2) Book (UPSERT via google_volume_id, avoids re-run issues)
    book_id = run_select_one(
        """
        INSERT INTO books (
          title, isbn, publication_date, publisher_id,
          google_volume_id, thumbnail_url, description
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (google_volume_id) DO UPDATE SET
          title = EXCLUDED.title,
          publisher_id = EXCLUDED.publisher_id
        RETURNING book_id;
        """,
        (
            "Test Book",
            None,
            "2020-01-01",
            publisher_id,
            "test-volume-001",
            "http://example.com/cover.jpg",
            "Test description",
        ),
    )[0]
    print("book_id:", book_id)

    # 3) Ensure at least one copy
    row = run_select_one(
        "SELECT copy_id FROM book_copies WHERE book_id = %s ORDER BY copy_id LIMIT 1;",
        (book_id,),
    )
    if row is None:
        copy_id = run_select_one(
            "INSERT INTO book_copies (book_id) VALUES (%s) RETURNING copy_id;",
            (book_id,),
        )[0]
    else:
        copy_id = row[0]
    print("copy_id:", copy_id)

    # 4) Patron (create or fetch)
    email = "patron.views.test@example.com"
    row = get_patron_by_email(email)
    if row is None:
        patron_id = create_patron("Views", "Tester", email)
        print("created patron_id:", patron_id)
    else:
        patron_id = row[0]
        print("existing patron_id:", patron_id)

    # 5) Ensure we can create a current loan for this patron
    # If chosen copy is already loaned, create a fresh copy.
    active = run_select_one(
        "SELECT 1 FROM loans WHERE copy_id = %s AND return_date IS NULL;",
        (copy_id,),
    )
    if active is not None:
        copy_id = run_select_one(
            "INSERT INTO book_copies (book_id) VALUES (%s) RETURNING copy_id;",
            (book_id,),
        )[0]
        print("copy was loaned; created new copy_id:", copy_id)

    run_execute(
        "INSERT INTO loans (borrower_id, copy_id) VALUES (%s, %s);",
        (patron_id, copy_id),
    )
    print("created a current loan")

    # 6) Create/update a review for that book
    run_execute(
        """
        INSERT INTO reviews (patron_id, book_id, review, rating)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (patron_id, book_id) DO UPDATE SET
          review = EXCLUDED.review,
          rating = EXCLUDED.rating,
          updated_at = CURRENT_TIMESTAMP;
        """,
        (patron_id, book_id, "Solid test review.", 4),
    )
    print("created/updated a review")

    print("\n=== Running patrons module tests ===")

    print("\n--- get_patron_by_email ---")
    row = get_patron_by_email(email)
    print(row)
    assert row is not None and row[0] == patron_id

    print("\n--- get_patron_current_loans ---")
    rows = get_patron_current_loans(patron_id)
    print(rows)
    assert len(rows) >= 1

    print("\n--- get_patron_loan_history ---")
    rows = get_patron_loan_history(patron_id)
    print(rows)
    assert len(rows) >= 1

    print("\n--- get_patron_reviews ---")
    rows = get_patron_reviews(patron_id)
    print(rows)
    assert len(rows) >= 1

    print("\n✅ Patrons module looks good.\n")


if __name__ == "__main__":
    main()