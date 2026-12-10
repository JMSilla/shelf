"""shelf stats"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone

from shelf.models import STATUSES, Book
from shelf.store import Store


def register(subparsers) -> None:
    parser = subparsers.add_parser("stats", help="show how your reading is going")
    parser.set_defaults(handler=run)


def count_books(books: list[Book], year: int | None = None) -> dict[str, int]:
    """Count the books with each status, and those finished in ``year``.

    ``year`` is a calendar year in UTC, by default the current one. Books with
    an unknown status are ignored.
    """
    if year is None:
        year = datetime.now(timezone.utc).year
    counts = {
        status: sum(book.status == status for book in books) for status in STATUSES
    }
    counts["finished this year"] = sum(
        book.status == "done" and finished_in(book, year) for book in books
    )
    return counts


def finished_in(book: Book, year: int) -> bool:
    """Whether the book has a finish date and it falls in ``year``.

    Timestamps are stored in UTC, so their year needs no conversion.
    """
    if book.finished_at is None:
        return False
    return datetime.fromisoformat(book.finished_at).year == year


def run(args: argparse.Namespace, store: Store) -> int:
    for label, count in count_books(store.load()).items():
        print(f"{label}: {count}")
    return 0
