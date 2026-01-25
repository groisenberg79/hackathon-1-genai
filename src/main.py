

# src/main.py
from __future__ import annotations

from typing import Optional, Sequence

from books import (
    search_local_books,
    get_book_details,
    get_book_availability,
    add_copies,
    upsert_book,
)
from google_books import search_google_books
from loans import checkout_book, checkin_copy
from patrons import (
    get_patron_by_email,
    create_patron,
    get_patron_current_loans,
    get_patron_loan_history,
    get_patron_reviews,
)
from reviews import upsert_review, list_reviews_for_book, get_avg_rating_for_book


# ----------------------------
# Small CLI helpers
# ----------------------------

def prompt_int(prompt: str) -> int:
    while True:
        s = input(prompt).strip()
        try:
            return int(s)
        except ValueError:
            print("Please enter a valid integer.")


def prompt_non_empty(prompt: str) -> str:
    while True:
        s = input(prompt).strip()
        if s:
            return s
        print("Input cannot be empty.")


def normalize_published_date(raw: Optional[str]) -> str:
    """
    Google Books can return YYYY, YYYY-MM, or YYYY-MM-DD.
    The DB needs DATE, so normalize:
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


def print_book_details(book_id: int) -> None:
    details = get_book_details(book_id)
    if details is None:
        print("Book not found.")
        return

    (
        _book_id,
        title,
        isbn,
        publication_date,
        publisher,
        google_volume_id,
        thumbnail_url,
        description,
        authors_csv,
        genres_csv,
        avg_rating,
    ) = details

    total, loaned, available = get_book_availability(book_id)

    print("\n--- Book Details ---")
    print(f"Book ID: {book_id}")
    print(f"Title: {title}")
    print(f"Authors: {authors_csv or 'Unknown'}")
    print(f"Publisher: {publisher}")
    print(f"Publication date: {publication_date}")
    print(f"ISBN: {isbn or 'N/A'}")
    print(f"Google volume id: {google_volume_id or 'N/A'}")
    print(f"Thumbnail: {thumbnail_url or 'N/A'}")
    print(f"Genres: {genres_csv or 'N/A'}")
    print(f"Average rating: {avg_rating if avg_rating is not None else 'N/A'}")
    print(f"Copies: total={total}, loaned={loaned}, available={available}")
    if description:
        snippet = description.strip().replace("\n", " ")
        if len(snippet) > 240:
            snippet = snippet[:240] + "..."
        print(f"Description: {snippet}")
    print("--------------------\n")


def choose_from_list(rows: Sequence[tuple], prompt: str = "Choose a number: ") -> Optional[int]:
    """
    Returns the chosen index (0-based) or None if user cancels.
    """
    if not rows:
        print("No results.")
        return None

    while True:
        s = input(prompt + "(Enter to cancel) ").strip()
        if s == "":
            return None
        if s.isdigit():
            idx = int(s) - 1
            if 0 <= idx < len(rows):
                return idx
        print("Invalid choice.")


# ----------------------------
# Patron mode
# ----------------------------

def patron_mode() -> None:
    print("\n=== Patron mode ===")
    email = prompt_non_empty("Enter your email: ").lower()
    patron = get_patron_by_email(email)

    if patron is None:
        print("No patron found with that email.")
        choice = input("Create a new patron profile? (y/n): ").strip().lower()
        if choice != "y":
            return
        first = prompt_non_empty("First name: ")
        last = prompt_non_empty("Last name: ")
        patron_id = create_patron(first, last, email)
        print(f"Created patron_id={patron_id}")
    else:
        patron_id = patron[0]
        print(f"Welcome back, {patron[1]} {patron[2]} (patron_id={patron_id})")

    while True:
        print("\nPatron Menu")
        print("1) Search local books")
        print("2) View book details")
        print("3) My current loans")
        print("4) My loan history")
        print("5) My reviews")
        print("6) Add/Update a review")
        print("0) Back to main menu")
        choice = input("Choice: ").strip()

        if choice == "0":
            return

        if choice == "1":
            q = prompt_non_empty("Search text (title/author/isbn): ")
            rows = search_local_books(q, limit=20)
            print("\nResults:")
            for i, r in enumerate(rows, start=1):
                book_id, title, isbn, pub_date, publisher = r
                print(f"{i}. book_id={book_id} | {title} | {isbn or 'N/A'} | {publisher} | {pub_date}")

        elif choice == "2":
            book_id = prompt_int("Enter book_id: ")
            print_book_details(book_id)
            # Also show latest reviews for this book
            avg = get_avg_rating_for_book(book_id)
            revs = list_reviews_for_book(book_id, limit=5)
            print(f"Average rating: {avg if avg is not None else 'N/A'}")
            if revs:
                print("Latest reviews:")
                for (pid, rating, review_text, created_at, updated_at) in revs:
                    snippet = review_text.strip().replace("\n", " ")
                    if len(snippet) > 120:
                        snippet = snippet[:120] + "..."
                    print(f"- patron_id={pid} | rating={rating} | {snippet}")
            else:
                print("No reviews yet.")

        elif choice == "3":
            rows = get_patron_current_loans(patron_id)
            if not rows:
                print("No current loans.")
            else:
                print("\nCurrent loans:")
                for loan_id, book_id, copy_id, title, start_at, due_at in rows:
                    print(f"- loan_id={loan_id} | book_id={book_id} | copy_id={copy_id} | {title} | start={start_at} | due={due_at}")

        elif choice == "4":
            rows = get_patron_loan_history(patron_id)
            if not rows:
                print("No loan history.")
            else:
                print("\nLoan history:")
                for loan_id, book_id, copy_id, title, start_at, return_at, status, days_borrowed in rows:
                    print(f"- loan_id={loan_id} | book_id={book_id} | copy_id={copy_id} | {title} | start={start_at} | return={return_at} | {status} | days={days_borrowed}")

        elif choice == "5":
            rows = get_patron_reviews(patron_id)
            if not rows:
                print("No reviews.")
            else:
                print("\nMy reviews:")
                for book_id, title, rating, review_text, created_at, updated_at in rows:
                    snippet = review_text.strip().replace("\n", " ")
                    if len(snippet) > 120:
                        snippet = snippet[:120] + "..."
                    print(f"- book_id={book_id} | {title} | rating={rating} | updated={updated_at} | {snippet}")

        elif choice == "6":
            book_id = prompt_int("Enter book_id to review: ")
            rating = prompt_int("Rating (1-5): ")
            review_text = prompt_non_empty("Review text: ")
            upsert_review(patron_id, book_id, rating, review_text)
            print("Saved review.")

        else:
            print("Invalid choice.")


# ----------------------------
# Librarian mode
# ----------------------------

def librarian_mode() -> None:
    print("\n=== Librarian mode ===")

    while True:
        print("\nLibrarian Menu")
        print("1) Search Google Books and add to local catalog")
        print("2) Add copies for a local book_id")
        print("3) Checkout a book to a patron")
        print("4) Checkin (return) a copy_id")
        print("5) View book details + availability")
        print("0) Back to main menu")
        choice = input("Choice: ").strip()

        if choice == "0":
            return

        if choice == "1":
            q = prompt_non_empty("Google Books search query: ")
            results = search_google_books(q, max_results=5)
            if not results:
                print("No results (or rate-limited). Try again.")
                continue

            print("\nGoogle results:")
            for i, r in enumerate(results, start=1):
                title = r.get("title")
                isbn = r.get("isbn") or "No ISBN"
                authors = ", ".join(r.get("authors") or []) or "Unknown"
                pub = r.get("publisher") or "Unknown Publisher"
                date = r.get("publishedDate") or "Unknown date"
                print(f"{i}. {title} | {authors} | {pub} | {date} | {isbn}")

            idx = choose_from_list(results, prompt="Choose a result number")
            if idx is None:
                continue
            r = results[idx]

            book_id = upsert_book(
                title=r["title"],
                publication_date=normalize_published_date(r.get("publishedDate")),
                publisher_name=r.get("publisher") or "Unknown Publisher",
                isbn=r.get("isbn"),
                google_volume_id=r.get("google_volume_id"),
                thumbnail_url=r.get("thumbnail_url"),
                description=r.get("description"),
                authors=r.get("authors") or [],
                genres=[],
            )
            print(f"Saved to local catalog with book_id={book_id}")

        elif choice == "2":
            book_id = prompt_int("Enter local book_id: ")
            count = prompt_int("How many copies to add? ")
            inserted = add_copies(book_id, count)
            print(f"Added {inserted} copies.")

        elif choice == "3":
            patron_email = prompt_non_empty("Patron email: ").lower()
            patron = get_patron_by_email(patron_email)
            if patron is None:
                print("Patron not found.")
                create = input("Create patron now? (y/n): ").strip().lower()
                if create != "y":
                    continue
                first = prompt_non_empty("First name: ")
                last = prompt_non_empty("Last name: ")
                patron_id = create_patron(first, last, patron_email)
                print(f"Created patron_id={patron_id}")
            else:
                patron_id = patron[0]

            book_id = prompt_int("Enter local book_id to checkout: ")
            result = checkout_book(patron_id, book_id)
            if result is None:
                print("No available copy for that book.")
            else:
                loan_id, copy_id = result
                print(f"Checked out copy_id={copy_id} (loan_id={loan_id}) to patron_id={patron_id}")

        elif choice == "4":
            copy_id = prompt_int("Enter copy_id to check in: ")
            result = checkin_copy(copy_id)
            if result is None:
                print("No active loan for that copy.")
            else:
                loan_id, borrower_id = result
                print(f"Checked in copy_id={copy_id} (loan_id={loan_id}) from patron_id={borrower_id}")

        elif choice == "5":
            book_id = prompt_int("Enter book_id: ")
            print_book_details(book_id)

        else:
            print("Invalid choice.")


# ----------------------------
# Main entrypoint
# ----------------------------

def main() -> None:
    while True:
        print("\n=== Book Lending & Review Tracker ===")
        print("1) Patron mode")
        print("2) Librarian mode")
        print("0) Exit")
        choice = input("Choice: ").strip()

        if choice == "0":
            print("Bye.")
            return
        if choice == "1":
            patron_mode()
        elif choice == "2":
            librarian_mode()
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()