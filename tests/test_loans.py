from loans import checkout_book, checkin_copy
from db import run_select_one, run_execute

patron_id = 3 
book_id = 4    

checkout_result = checkout_book(patron_id, book_id)
print("Checkout:", checkout_result)

# If no copy is available, create a new copy and try again.
if checkout_result is None:
    new_copy_id = run_select_one(
        "INSERT INTO book_copies (book_id) VALUES (%s) RETURNING copy_id;",
        (book_id,),
    )[0]
    print("No available copy; created new copy_id:", new_copy_id)

    checkout_result = checkout_book(patron_id, book_id)
    print("Checkout (after creating copy):", checkout_result)

if checkout_result is None:
    print("Still no available copy after creating one (unexpected).")
else:
    loan_id, copy_id = checkout_result
    checkin_result = checkin_copy(copy_id)
    print("Checkin:", checkin_result)