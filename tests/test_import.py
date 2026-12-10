from tests.support import ShelfTestCase


class ImportCommandTest(ShelfTestCase):
    def write_csv(self, text: str, name: str = "books.csv", encoding: str = "utf-8") -> str:
        path = self.home / name
        path.write_text(text, encoding=encoding)
        return str(path)

    def test_import_into_an_empty_shelf(self):
        path = self.write_csv(
            "title,author\n"
            "Dune,Frank Herbert\n"
            "Kindred,Octavia E. Butler\n"
            "Beloved,Toni Morrison\n"
        )

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Dune by Frank Herbert",
            "Added #2 [to-read] Kindred by Octavia E. Butler",
            "Added #3 [to-read] Beloved by Toni Morrison",
            "Imported 3 books.",
        ])
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [to-read] Kindred by Octavia E. Butler",
            "#3 [to-read] Beloved by Toni Morrison",
        ])

    def test_ids_continue_after_the_books_on_the_shelf(self):
        self.shelf("add", "Dune", "Frank Herbert", "--status", "reading")
        path = self.write_csv("title,author\nKindred,Octavia E. Butler\n")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #2 [to-read] Kindred by Octavia E. Butler",
            "Imported 1 book.",
        ])
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [reading] Dune by Frank Herbert",
            "#2 [to-read] Kindred by Octavia E. Butler",
        ])

    def test_a_quoted_title_with_a_comma_stays_in_one_piece(self):
        path = self.write_csv('title,author\n"I, Robot",Isaac Asimov\n')

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Added #1 [to-read] I, Robot by Isaac Asimov", result.stdout)

    def test_a_byte_order_mark_and_blank_lines_are_ignored(self):
        path = self.write_csv(
            "title,author\n\nDune,Frank Herbert\n\n", encoding="utf-8-sig"
        )

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Dune by Frank Herbert",
            "Imported 1 book.",
        ])

    def test_a_header_only_file_imports_nothing(self):
        path = self.write_csv("title,author\n")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Imported 0 books.\n")


BOOKS_CSV = (
    "title,author\n"
    "A Wizard of Earthsea,Ursula K. Le Guin\n"
    "Piranesi,Susanna Clarke\n"
    "A Wizard of Earthsea,Ursula K. Le Guin\n"
    '"I, Robot",Isaac Asimov\n'
    "A Psalm for the Wild-Built,Becky Chambers\n"
    "Piranesi,Susanna Clarke\n"
    "The Fifth Season,N. K. Jemisin\n"
)


class ImportDuplicatesTest(ShelfTestCase):
    def write_csv(self, text: str) -> str:
        path = self.home / "books.csv"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_a_book_already_on_the_shelf_is_skipped_with_its_line(self):
        self.shelf("add", "Dune", "Frank Herbert", "--status", "reading")
        path = self.write_csv(
            "title,author\nKindred,Octavia E. Butler\nDune,Frank Herbert\n"
        )

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #2 [to-read] Kindred by Octavia E. Butler",
            "Skipped duplicate: Dune by Frank Herbert (line 3)",
            "Imported 1 book, skipped 1 duplicate.",
        ])
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [reading] Dune by Frank Herbert",
            "#2 [to-read] Kindred by Octavia E. Butler",
        ])

    def test_a_row_repeated_in_the_same_file_is_skipped(self):
        path = self.write_csv(
            "title,author\n"
            "Dune,Frank Herbert\n"
            "Kindred,Octavia E. Butler\n"
            "Dune,Frank Herbert\n"
        )

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Dune by Frank Herbert",
            "Added #2 [to-read] Kindred by Octavia E. Butler",
            "Skipped duplicate: Dune by Frank Herbert (line 4)",
            "Imported 2 books, skipped 1 duplicate.",
        ])

    def test_only_an_exact_match_is_a_duplicate(self):
        self.shelf("add", "Piranesi", "Susanna Clarke")
        path = self.write_csv(
            "title,author\n"
            "piranesi,Susanna Clarke\n"
            "Piranesi,Someone Else\n"
            "Piranesi ,Susanna Clarke\n"
        )

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #2 [to-read] piranesi by Susanna Clarke",
            "Added #3 [to-read] Piranesi by Someone Else",
            "Added #4 [to-read] Piranesi  by Susanna Clarke",
            "Imported 3 books.",
        ])

    def test_the_sample_file_skips_its_two_repeated_rows(self):
        path = self.write_csv(BOOKS_CSV)

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] A Wizard of Earthsea by Ursula K. Le Guin",
            "Added #2 [to-read] Piranesi by Susanna Clarke",
            "Skipped duplicate: A Wizard of Earthsea by Ursula K. Le Guin (line 4)",
            "Added #3 [to-read] I, Robot by Isaac Asimov",
            "Added #4 [to-read] A Psalm for the Wild-Built by Becky Chambers",
            "Skipped duplicate: Piranesi by Susanna Clarke (line 7)",
            "Added #5 [to-read] The Fifth Season by N. K. Jemisin",
            "Imported 5 books, skipped 2 duplicates.",
        ])

    def test_importing_the_same_file_twice_changes_nothing_the_second_time(self):
        path = self.write_csv(BOOKS_CSV)
        self.shelf("import", path)
        shelf_before = self.shelf_path.read_text(encoding="utf-8")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(line.startswith("Skipped duplicate: ") for line in lines[:7]))
        self.assertEqual(lines[-1], "Imported 0 books, skipped 7 duplicates.")
        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), shelf_before)
        self.assertEqual(len(self.shelf("list").stdout.splitlines()), 5)


class ImportErrorTest(ShelfTestCase):
    """Every error exits with 1 and leaves the shelf file as it was."""

    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf_before = self.shelf_path.read_text(encoding="utf-8")

    def import_text(self, text: str) -> tuple:
        path = self.home / "books.csv"
        path.write_text(text, encoding="utf-8")
        return self.shelf("import", str(path)), str(path)

    def assert_failed_with(self, result, message: str) -> None:
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, f"shelf: error: {message}\n")
        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), self.shelf_before)

    def test_a_missing_file(self):
        path = str(self.home / "missing.csv")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.startswith(f"shelf: error: cannot read {path}: "))
        self.assertEqual(self.shelf_path.read_text(encoding="utf-8"), self.shelf_before)

    def test_a_wrong_header(self):
        result, path = self.import_text("name,writer\nKindred,Octavia E. Butler\n")

        self.assert_failed_with(result, f"{path}: expected the header title,author")

    def test_an_empty_file_has_no_header(self):
        result, path = self.import_text("")

        self.assert_failed_with(result, f"{path}: expected the header title,author")

    def test_a_row_with_too_many_fields_names_its_line(self):
        result, path = self.import_text(
            "title,author\nKindred,Octavia E. Butler\nI, Robot,Isaac Asimov\n"
        )

        self.assert_failed_with(result, f"{path} line 3: expected a title and an author")

    def test_a_row_with_only_a_title(self):
        result, path = self.import_text("title,author\nKindred\n")

        self.assert_failed_with(result, f"{path} line 2: expected a title and an author")

    def test_a_row_with_an_empty_author(self):
        result, path = self.import_text("title,author\nKindred,\n")

        self.assert_failed_with(result, f"{path} line 2: expected a title and an author")
