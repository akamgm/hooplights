import os
import time

from hooplights import (
    export_highlights_to_csv,
    get_borrow_history,
    get_highlights,
)

FILENAME = "hoopla_highlights.csv"


def main():
    """Fetches and exports highlights for all ebooks in the borrow history."""
    if os.path.exists(FILENAME):
        os.remove(FILENAME)

    page = 1
    page_size = 25
    total_highlights = 0

    while True:
        print(f"Fetching borrow history page {page}...")
        history = get_borrow_history(page, page_size)
        if not history:
            break

        for item in history:
            if (
                item.get("title")
                and item["title"].get("kind", {}).get("name") == "EBOOK"
            ):
                title_id = item["title"]["titleId"]
                title = item["title"]["title"]
                author = item["title"].get("primaryArtist", {}).get("name", "")
                print(f"Fetching highlights for '{title}' by {author}...")
                time.sleep(1)  # Add a delay to avoid overwhelming the server
                highlights = get_highlights(title_id)
                if highlights:
                    enriched_highlights = []
                    for h in highlights:
                        h["title"] = title
                        h["author"] = author
                        enriched_highlights.append(h)

                    export_highlights_to_csv(enriched_highlights, FILENAME)
                    total_highlights += len(highlights)
                    print(f"Found {len(highlights)} highlights.")
                else:
                    print("No highlights found.")

        if len(history) < page_size:
            break
        page += 1

    print(f"\nSuccessfully exported {total_highlights} highlights to {FILENAME}")


if __name__ == "__main__":
    main()
