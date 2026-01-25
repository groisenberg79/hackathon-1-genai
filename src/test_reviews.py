from reviews import upsert_review, list_reviews_for_book, get_avg_rating_for_book

patron_id = 3
book_id = 5

upsert_review(patron_id, book_id, 5, "Great book.")
print("avg:", get_avg_rating_for_book(book_id))
print("reviews:", list_reviews_for_book(book_id, limit=10))