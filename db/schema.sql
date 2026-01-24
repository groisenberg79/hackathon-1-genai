CREATE TABLE authors(
	author_id SERIAL PRIMARY KEY,
	first_name TEXT NOT NULL,
	last_name TEXT NOT NULL
);

CREATE TABLE publishers(
	publisher_id SERIAL PRIMARY KEY,
	publisher TEXT NOT NULL UNIQUE
);

CREATE TABLE genres(
	genre_id SERIAL PRIMARY KEY,
	genre_name TEXT NOT NULL UNIQUE
);

CREATE TABLE books(
	book_id SERIAL PRIMARY KEY,
	title TEXT NOT NULL,
	isbn TEXT UNIQUE,
	publication_date DATE NOT NULL,
	publisher_id INTEGER NOT NULL,
	google_volume_id TEXT UNIQUE,
	thumbnail_url TEXT,
	description TEXT,
	
	CONSTRAINT books_publisher_id_fkey 
	FOREIGN KEY (publisher_id) REFERENCES publishers(publisher_id),
		
	CONSTRAINT books_isbn_length_chk 
	CHECK (isbn IS NULL OR LENGTH(TRIM(isbn)) IN (10,13)),

	CONSTRAINT books_thumbnail_url_chk
	CHECK (thumbnail_url IS NULL OR thumbnail_url LIKE 'http%'),

	CONSTRAINT books_isbn_google_volume_chk
	CHECK (isbn IS NOT NULL OR google_volume_id IS NOT NULL),

	CONSTRAINT books_google_volume_minimal_length_chk
	CHECK (google_volume_id IS NULL OR length(trim(google_volume_id)) > 0)
);

CREATE TABLE book_authors(
	author_id INTEGER NOT NULL,
	book_id INTEGER NOT NULL,
	author_order SMALLINT NOT NULL,

	CONSTRAINT book_authors_pkey
	PRIMARY KEY(book_id, author_id),

	CONSTRAINT book_authors_book_id_author_order_key
	UNIQUE(book_id, author_order),

	CONSTRAINT book_authors_author_order_chk
	CHECK (author_order >= 1),

	CONSTRAINT book_authors_author_id_fkey 
	FOREIGN KEY (author_id) REFERENCES authors(author_id)
		ON DELETE CASCADE,

	CONSTRAINT book_authors_book_id_fkey 
	FOREIGN KEY (book_id) REFERENCES books(book_id)
		ON DELETE CASCADE
);

CREATE TABLE book_genres(
	book_id INTEGER NOT NULL,
	genre_id INTEGER NOT NULL,

	CONSTRAINT book_genres_pkey PRIMARY KEY (book_id, genre_id),

	CONSTRAINT book_genres_book_id_fkey
	FOREIGN KEY (book_id) REFERENCES books(book_id)
		ON DELETE CASCADE,

	CONSTRAINT book_genres_genre_id_fkey
	FOREIGN KEY (genre_id) REFERENCES genres(genre_id)
		ON DELETE CASCADE
);

CREATE TABLE patrons (
    patron_id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name  VARCHAR(50) NOT NULL,
    email      VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE book_copies(
	copy_id SERIAL PRIMARY KEY,
	book_id INTEGER NOT NULL,

	CONSTRAINT book_copies_book_id_fkey 
	FOREIGN KEY (book_id) REFERENCES books(book_id)
		ON DELETE CASCADE
);

CREATE TABLE loans(
	loan_id SERIAL PRIMARY KEY,
	borrower_id INTEGER NOT NULL,
	copy_id INTEGER NOT NULL,
	loan_start_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
	return_date TIMESTAMPTZ NULL,
	
	CONSTRAINT loans_borrower_id_fkey
	FOREIGN KEY (borrower_id) REFERENCES patrons(patron_id)
		ON DELETE CASCADE,

	CONSTRAINT loans_copy_id_fkey
	FOREIGN KEY (copy_id) REFERENCES book_copies(copy_id)
		ON DELETE CASCADE,

	CONSTRAINT loans_return_after_start_chk
	CHECK (return_date IS NULL OR return_date >= loan_start_date)
);

CREATE UNIQUE INDEX loans_one_active_loan_per_copy 
ON loans (copy_id)
WHERE return_date IS NULL;

CREATE INDEX loans_current_by_borrower
ON loans (borrower_id)
WHERE return_date IS NULL;

CREATE TABLE reviews(
	patron_id INTEGER NOT NULL,
	book_id INTEGER NOT NULL,
	review TEXT NOT NULL,
	rating SMALLINT NOT NULL,
	created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
	updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

	CONSTRAINT reviews_patron_id_book_id_pkey 
	PRIMARY KEY (patron_id, book_id),

	CONSTRAINT reviews_patron_id_fkey
	FOREIGN KEY (patron_id) REFERENCES patrons(patron_id)
		ON DELETE CASCADE,

	CONSTRAINT reviews_book_id_fkey
	FOREIGN KEY (book_id) REFERENCES books(book_id)
		ON DELETE CASCADE,

	CONSTRAINT reviews_rating_chk 
	CHECK (rating BETWEEN 1 AND 5),

	CONSTRAINT reviews_minimal_length_chk
	CHECK (length(trim(review)) > 0) 
);