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


def read_rows(name: str) -> list[tuple[int, str, str]]:
    """The (line, title, author) rows of a CSV file, in file order.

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
            rows.append((reader.line_num, row[0], row[1]))
    except csv.Error as error:
        raise ShelfError(f"{name} line {reader.line_num}: {error}") from error
    return rows


def plural(count: int, word: str) -> str:
    return f"{count} {word if count == 1 else word + 's'}"


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(args.file)
    books = store.load()
    # A row is a duplicate when its exact (title, author) pair is already on
    # the shelf or was added earlier from this file.
    seen = {(book.title, book.author) for book in books}
    next_id = max((book.id for book in books), default=0) + 1
    added: list[Book] = []
    lines: list[str] = []
    for line, title, author in rows:
        if (title, author) in seen:
            lines.append(f"Skipped duplicate: {title} by {author} (line {line})")
            continue
        seen.add((title, author))
        book = Book(id=next_id + len(added), title=title, author=author)
        added.append(book)
        lines.append(f"Added {book}")
    # Save once, after the whole file has been read, so a bad file never
    # leaves half an import on the shelf.
    store.save(books + added)
    for text in lines:
        print(text)
    skipped = len(rows) - len(added)
    summary = f"Imported {plural(len(added), 'book')}"
    if skipped:
        summary += f", skipped {plural(skipped, 'duplicate')}"
    print(summary + ".")
    return 0
