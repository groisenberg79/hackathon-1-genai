from books import upsert_book, add_copies, search_local_books, get_book_details, get_book_availability

book_id = upsert_book(
    title="Test Book 2",
    publication_date="2020-01-01",
    publisher_name="Test Publisher",
    google_volume_id="test-volume-002",
    thumbnail_url="http://example.com/cover2.jpg",
    description="Another test book.",
    authors=["Alice Example", "Bob Example"],
    genres=["Programming"],
)

print("book_id:", book_id)
print("added copies:", add_copies(book_id, 2))
print("search:", search_local_books("Test Book", limit=10))
print("details:", get_book_details(book_id))
print("availability:", get_book_availability(book_id))