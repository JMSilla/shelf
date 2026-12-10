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
