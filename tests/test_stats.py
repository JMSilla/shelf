import json
import unittest

from shelf.commands.stats import count_books
from shelf.models import Book
from tests.support import ShelfTestCase


def make_books(*rows: tuple[str, str | None]) -> list[Book]:
    """Build one book per (status, finished_at) pair, with fixed timestamps."""
    return [
        Book(
            id=number,
            title=f"Book {number}",
            author="Author",
            status=status,
            added_at="2000-01-01T00:00:00+00:00",
            finished_at=finished_at,
        )
        for number, (status, finished_at) in enumerate(rows, start=1)
    ]


class CountBooksTest(unittest.TestCase):
    def test_counts_the_books_with_each_status(self):
        books = make_books(
            ("to-read", None),
            ("to-read", None),
            ("reading", None),
            ("done", "2025-03-01T12:00:00+00:00"),
            ("done", "2026-03-01T12:00:00+00:00"),
            ("done", "2026-05-10T12:00:00+00:00"),
        )

        self.assertEqual(
            count_books(books, year=2026),
            {"to-read": 2, "reading": 1, "done": 3, "finished this year": 2},
        )

    def test_the_year_starts_at_midnight_utc(self):
        last_second_of_2025 = make_books(("done", "2025-12-31T23:59:59+00:00"))
        first_second_of_2026 = make_books(("done", "2026-01-01T00:00:00+00:00"))

        self.assertEqual(count_books(last_second_of_2025, year=2026)["finished this year"], 0)
        self.assertEqual(count_books(first_second_of_2026, year=2026)["finished this year"], 1)

    def test_a_done_book_without_a_finish_date_is_not_finished_this_year(self):
        books = make_books(("done", None))

        self.assertEqual(
            count_books(books, year=2026),
            {"to-read": 0, "reading": 0, "done": 1, "finished this year": 0},
        )

    def test_unknown_statuses_are_ignored(self):
        books = make_books(
            ("to-read", None),
            ("reading", None),
            ("done", "2026-03-01T12:00:00+00:00"),
            ("abandoned", "2026-03-01T12:00:00+00:00"),
        )

        self.assertEqual(
            count_books(books, year=2026),
            {"to-read": 1, "reading": 1, "done": 1, "finished this year": 1},
        )


class StatsCommandTest(ShelfTestCase):
    def write_shelf(self, books: list[Book]) -> None:
        records = [book.to_dict() for book in books]
        self.shelf_path.write_text(json.dumps(records), encoding="utf-8")

    def test_stats_prints_exactly_four_lines(self):
        # The command uses the real current year, so the finish dates are far
        # in the past: they are never "this year", whenever the test runs.
        self.write_shelf(make_books(
            ("to-read", None),
            ("to-read", None),
            ("reading", None),
            ("done", "2000-01-01T12:00:00+00:00"),
            ("done", "2000-06-01T12:00:00+00:00"),
            ("done", "2000-12-01T12:00:00+00:00"),
        ))

        result = self.shelf("stats")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "to-read: 2\nreading: 1\ndone: 3\nfinished this year: 0\n",
        )

    def test_an_empty_shelf_prints_zeros(self):
        result = self.shelf("stats")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "to-read: 0\nreading: 0\ndone: 0\nfinished this year: 0\n",
        )

    def test_a_book_just_finished_counts_as_finished_this_year(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("finish", "1")

        result = self.shelf("stats")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "to-read: 0\nreading: 0\ndone: 1\nfinished this year: 1\n",
        )

    def test_stats_does_not_modify_the_shelf_file(self):
        self.shelf("add", "Dune", "Frank Herbert", "--status", "done")
        before = self.shelf_path.read_bytes()
        modified = self.shelf_path.stat().st_mtime_ns

        result = self.shelf("stats")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.shelf_path.read_bytes(), before)
        self.assertEqual(self.shelf_path.stat().st_mtime_ns, modified)
