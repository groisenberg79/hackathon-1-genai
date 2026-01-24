from db import run_select_one, run_execute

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
    return run_select_one(sql, (first_name, last_name, email))