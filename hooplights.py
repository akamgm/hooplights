import csv
import os
import time

import requests

API_URL = "https://patron-api-gateway.hoopladigital.com/graphql"
AUTH_TOKEN = os.environ.get("HOOPLA_API_TOKEN")

HEADERS = {
    "Authorization": "Bearer " + AUTH_TOKEN if AUTH_TOKEN else "",
    "Content-Type": "application/json",
    "apollographql-client-name": "hoopla-www",
    "apollographql-client-version": "5.3.5",
    "Origin": "https://www.hoopladigital.com",
    "Referer": "https://www.hoopladigital.com/",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15",
}


def get_borrow_history(page=1, page_size=25):
    """Fetches the borrow history from Hoopla."""
    query = """
    query GetPatronHistoryQuery($historyAudience: HistoryAudience, $page: ConstrainNumberMIN1, $pageSize: ConstrainNumberMIN1) {
      history(
        criteria: {pagination: {page: $page, pageSize: $pageSize}, audience: $historyAudience}
      ) {
        id
        borrowedDate
        episode {
          title
          __typename
        }
        title {
          ...TitleListItemFragment
          __typename
        }
        licenseType
        __typename
      }
    }

    fragment TitleOverlayFragment on TitleOverlay {
      name
      backColor
      foreColor
      __typename
    }

    fragment TitleListItemFragment on Title {
      id
      artKey
      issueNumberDescription
      kind {
        name
        __typename
      }
      overlay {
        ...TitleOverlayFragment
        __typename
      }
      parentalAdvisory
      primaryArtist {
        name
        __typename
      }
      releaseDate
      title
      titleId
      status
      licenseType
      __typename
      bingePassType
      holdsPerCopy
      playbackPosition {
        percentComplete
        __typename
      }
      tracks {
        segmentNumber
        __typename
      }
      zombieHoldCount
    }
    """
    payload = {
        "operationName": "GetPatronHistoryQuery",
        "variables": {"page": page, "pageSize": page_size},
        "query": query,
    }
    for i in range(3):
        try:
            response = requests.post(API_URL, json=payload, headers=HEADERS)
            response.raise_for_status()
            return response.json().get("data", {}).get("history", [])
        except requests.exceptions.HTTPError as e:
            if e.response.status_code >= 500:
                print(f"Server error: {e}. Retrying in 5 seconds...")
                time.sleep(5)
            else:
                raise e
    raise Exception("Failed to fetch borrow history after 3 retries.")


def get_highlights(content_id):
    """Fetches the highlights for a given content_id."""
    query = """
    query GetHighlightsListQuery($contentId: ID!) {
      highlights(contentId: $contentId) {
        id
        createdDate
        pageInChapter
        snippet
        note
      }
    }
    """
    payload = {
        "operationName": "GetHighlightsListQuery",
        "variables": {"contentId": str(content_id)},
        "query": query,
    }
    for i in range(3):
        try:
            response = requests.post(API_URL, json=payload, headers=HEADERS)
            response.raise_for_status()
            return response.json().get("data", {}).get("highlights", [])
        except requests.exceptions.HTTPError as e:
            if e.response.status_code >= 500:
                print(f"Server error: {e}. Retrying in 5 seconds...")
                time.sleep(5)
            else:
                raise e
    return []


def _format_date(date_str):
    """Formats the date string from Hoopla API to Readwise format."""
    if not date_str:
        return ""
    # Assuming date_str is in format 'YYYY-MM-DDTHH:MM:SS.sssZ'
    return date_str.split("T")[0] + " " + date_str.split("T")[1].split(".")[0]


def export_highlights_to_csv(highlights, filename="hoopla_highlights.csv"):
    """Appends highlights to a CSV file in Readwise format."""
    if not highlights:
        return

    keys = ["Highlight", "Title", "Author", "URL", "Note", "Location", "Date"]
    file_exists = os.path.isfile(filename)

    with open(filename, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        if not file_exists:
            writer.writeheader()
        for h in highlights:
            row = {
                "Highlight": h.get("snippet", ""),
                "Title": h.get("title", ""),
                "Author": h.get("author", ""),
                "URL": "",
                "Note": h.get("note", ""),
                "Location": h.get("pageInChapter", ""),
                "Date": _format_date(h.get("createdDate", "")),
            }
            writer.writerow(row)
