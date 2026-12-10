"""shelf import FILE"""

from __future__ import annotations

import argparse
import csv
import io
from pathlib import Path

from shelf.models import Book
from shelf.store import ShelfError, Store

HEADER = ["title", "author"]


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "import", help="add books from a CSV file with a title,author header"
    )
    parser.add_argument("file", metavar="FILE", help="the CSV file to read")
    parser.set_defaults(handler=run)


def read_rows(name: str) -> list[tuple[str, str]]:
    """The (title, author) pairs of a CSV file, in file order.

    Raises ``ShelfError`` if the file cannot be read, the header is not
    exactly ``title,author``, or a row is not one non-empty title and one
    non-empty author. Blank lines are skipped.
    """
    try:
        # utf-8-sig drops the byte-order mark some editors put at the start.
        text = Path(name).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise ShelfError(f"cannot read {name}: {error}") from error

    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        if next(reader, None) != HEADER:
            raise ShelfError(f"{name}: expected the header title,author")
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != 2 or not row[0] or not row[1]:
                raise ShelfError(
                    f"{name} line {reader.line_num}: expected a title and an author"
                )
            rows.append((row[0], row[1]))
    except csv.Error as error:
        raise ShelfError(f"{name} line {reader.line_num}: {error}") from error
    return rows


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(args.file)
    books = store.load()
    next_id = max((book.id for book in books), default=0) + 1
    added = [
        Book(id=book_id, title=title, author=author)
        for book_id, (title, author) in enumerate(rows, start=next_id)
    ]
    # Save once, after the whole file has been read, so a bad file never
    # leaves half an import on the shelf.
    store.save(books + added)
    for book in added:
        print(f"Added {book}")
    print(f"Imported {len(added)} {'book' if len(added) == 1 else 'books'}.")
    return 0
