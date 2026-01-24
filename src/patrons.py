from db import run_select_one, run_select_all

def get_patron_by_email(email: str):
    sql = """
    SELECT patron_id, first_name, last_name, email
    FROM patrons
    WHERE email = %s;
    """
    return run_select_one(sql, (email,))

def create_patron(first_name: str, last_name: str, email: str):
    sql = """
    INSERT INTO patrons(first_name, last_name, email)
    VALUES (%s, %s, %s)
    RETURNING patron_id;
    """
    row = run_select_one(sql, (first_name, last_name, email))
    return row[0] if row else None

def get_patron_current_loans(patron_id: int):
    sql = """
    SELECT 
        l.loan_id, 
        b.book_id, 
        l.copy_id, 
        b.title, 
        l.loan_start_date, 
        l.loan_start_date + INTERVAL '14 days' AS due_at
    FROM loans l
    JOIN book_copies bc ON l.copy_id = bc.copy_id
    JOIN books b ON bc.book_id = b.book_id
    WHERE   l.return_date IS NULL 
        AND l.borrower_id = %s
    ORDER BY l.loan_start_date DESC;
    """
    return run_select_all(sql, (patron_id,))

def get_patron_loan_history(patron_id: int):
    sql = """
    SELECT 
        l.loan_id, 
        b.book_id, 
        l.copy_id, 
        b.title, 
        l.loan_start_date,
        l.return_date,
        CASE
            WHEN l.return_date IS NULL THEN 'CURRENT'
            ELSE 'RETURNED'
        END AS status,
        CASE
            WHEN l.return_date IS NULL THEN DATE_PART('day', NOW() - l.loan_start_date)::int
            ELSE DATE_PART('day', l.return_date - l.loan_start_date)::int
        END AS days_borrowed
    FROM loans l
    JOIN book_copies bc ON l.copy_id = bc.copy_id
    JOIN books b ON bc.book_id = b.book_id
    WHERE l.borrower_id = %s
    ORDER BY l.loan_start_date DESC;
    """
    return run_select_all(sql, (patron_id,))

def get_patron_reviews(patron_id: int):
    sql = """
    SELECT 
        b.book_id,
        b.title,
        r.rating,
        r.review,
        r.created_at,
        r.updated_at
    FROM reviews r
    JOIN books b ON r.book_id = b.book_id
    WHERE r.patron_id = %s
    ORDER BY r.updated_at DESC, b.book_id DESC;
    """
    return run_select_all(sql, (patron_id,))