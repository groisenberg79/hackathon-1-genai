# src/test_patrons.py
from patrons import get_patron_by_email, create_patron


def main():
    # Use a dummy email that you don't mind living in your local DB.
    # If you want the script to be re-runnable without errors, change this email
    # each time, or add cleanup logic later.
    email = "test.patron@example.com"
    first = "Test"
    last = "Patron"

    print("\n--- 1) Lookup before creation (should be None) ---")
    row = get_patron_by_email(email)
    print("get_patron_by_email =>", row)

    print("\n--- 2) Create patron (should succeed) ---")
    try:
        created = create_patron(first, last, email)
        # created is usually a tuple like (patron_id,)
        print("create_patron =>", created)
    except Exception as e:
        print("create_patron raised an unexpected error:")
        print(repr(e))
        return

    print("\n--- 3) Lookup after creation (should be a row) ---")
    row = get_patron_by_email(email)
    print("get_patron_by_email =>", row)

    print("\n--- 4) Create same email again (should FAIL due to UNIQUE email) ---")
    try:
        create_patron(first, last, email)
        print("ERROR: second create_patron unexpectedly succeeded (this should not happen).")
    except Exception as e:
        print("Expected failure happened:")
        print(repr(e))

    print("\nDone.\n")


if __name__ == "__main__":
    main()