# Book Lending & Review Tracker

## Overview

This project is a backend-focused Python application for managing a small book lending library.  
It allows users to search for books, track physical copies and loans, and write reviews, while integrating external book metadata from the Google Books API.

The main goal of the project is to demonstrate **relational database design**, **SQL correctness**, and **clean interaction between Python and PostgreSQL**, rather than frontend development or user authentication.

The application is implemented as a simple **command-line interface (CLI)** with two distinct roles:
- **Patron** (library user)
- **Librarian** (catalog and lending management)

---

## Features

### Patron Mode
- Search the local book catalog (by title, author, or ISBN)
- View detailed book information:
  - authors, publisher, publication date
  - availability (total / loaned / available copies)
  - average rating and recent reviews
- View current loans
- View loan history
- Write or update a review for a book (one review per patron per book)

### Librarian Mode
- Search books using the **Google Books API**
- Import selected books into the local database (metadata caching)
- Add physical copies of a book
- Check out a book to a patron
- Check in (return) a book copy
- View book details and availability

---

## Technology Stack

- **Python 3**
- **PostgreSQL**
- **psycopg2** (database access)
- **requests** (Google Books API)
- **python-dotenv** (environment variables)

---

## Database Design

The database schema was designed explicitly for this project and includes:

- `books`, `authors`, `publishers`, `genres`
- junction tables for many-to-many relationships (`book_authors`, `book_genres`)
- `book_copies` to model physical inventory
- `loans` with constraints to prevent double-lending of a copy
- `patrons`
- `reviews` (one review per patron per book)

Key design decisions:
- Referential integrity enforced via foreign keys
- Business rules (e.g. “one active loan per copy”) enforced at the database level
- Reviews are updated in place rather than duplicated
- External API data is cached locally to avoid repeated calls

---

## External API Integration

The project integrates with the **Google Books API** to retrieve book metadata:
- title
- authors
- publisher
- publication date
- ISBN
- description
- thumbnail URL

Only selected books are stored locally, identified by `google_volume_id`, ensuring the database remains the source of truth once a book is imported.

---

## Project Structure

```
src/
├── main.py            # CLI entry point (patron / librarian modes)
├── db.py              # Database connection and query helpers
├── books.py           # Book catalog logic
├── patrons.py         # Patron-related queries
├── loans.py           # Lending / returning logic
├── reviews.py         # Reviews and ratings
├── google_books.py    # Google Books API wrapper
```
---

## Setup Instructions

### 1. Create a virtual environment
```bash
python -m venv .venv
source .venv/bin/activate
```
### 2. Install dependencies

```
pip install psycopg2-binary requests python-dotenv
```

### 3. Create a .env file

```DB_NAME=your_db_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=127.0.0.1
DB_PORT=5432

GOOGLE_BOOKS_API_KEY=your_google_books_api_key
```

### 4. Initialize the database

Run the provided `schema.sql` file against your PostgreSQL database

### 5. Run the application

```
python src/main.py
```
## Scope and Limitations

Out of scope by design:

- User authentication
- Web frontend
- Deployment
- Permissions beyond simple role separation

The focus of the project is **data modeling**, **SQL logic**, and **backend correctness**, not UI or scalability.

## Motivation

This project was built as part of a bootcamp hackathon with an emphasis on:

- learning relational database design
- understanding how application logic and database constraints interact
- integrating external APIs without relying on them as primary storage

## Author

Built by **Gabriel Roisenberg Rodrigues**