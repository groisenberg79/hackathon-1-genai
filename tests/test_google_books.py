from google_books import search_google_books

results = search_google_books("The Pragmatic Programmer", max_results=3)
for r in results:
    print(r["google_volume_id"], "|", r["title"], "|", r["isbn"])