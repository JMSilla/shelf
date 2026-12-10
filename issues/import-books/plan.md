# Plan: `python3 -m shelf import FILE`

## Status

- [x] Task 1: Read the CSV and import new books (commit `50a5380`)
- [x] Task 2: Skip rows that are already on the shelf

## Decisions

- **Duplicates: skip them and say so (option A).** A duplicate row is not added. The command prints a line naming it, counts it in the summary, and still exits with 0. Reason: you can review possible errors in the CSV file, and running the same import twice doesn't fail.
- **What counts as a duplicate.** The title and the author must both match exactly, including capitals (case-sensitive). No spaces are trimmed, so `Piranesi ` with a trailing space is a different book.
- **What it's compared against.** The books already on the shelf, plus the rows added earlier from the same file.

### Options considered for duplicates

| Option | Behavior | Why choose it |
| --- | --- | --- |
| **A. Skip it and say so (chosen)** | Not added. Prints `Skipped duplicate: …` and counts it in the summary. Exit code 0. | Running the same import twice is safe, and nothing is hidden. |
| B. Skip it quietly | Same as A, but only the summary mentions duplicates. | Quieter output for big files, but you can't see which rows were skipped. |
| C. Reject the whole file | Nothing imported, `shelf: error: …`, exit code 1. | Treats a duplicate as a mistake in the file, but `books.csv` would always fail. |
| D. Add it anyway | Every row becomes a book. | Allows repeated entries, but a second import doubles the shelf. |
| E. A flag such as `--on-duplicate skip\|error\|add` | The user picks one of the above. | The most flexible, but more code and tests for modes that may never be used. |

## Design that applies to both tasks

- **One new file for the command:** `shelf/commands/import_books.py`. The CLI finds it automatically, so `cli.py`, `store.py` and the other commands don't change. The file isn't called `import.py` because `import` is a reserved word in Python.
- **Tests in one new file:** `tests/test_import.py`. Each test writes its own CSV into the temporary folder and runs the real CLI.
- **The shelf is saved once.** The command loads the shelf, adds all the rows in memory, then saves. If the file has an error anywhere, nothing is saved.
- **Imported books get the defaults.** Status `to-read`, and ids continue from the highest id already on the shelf.

## Task 1: Read the CSV and import new books — done

Commit `50a5380`.

### Behavior

- The command is `shelf import FILE`. Its help line reads "add books from a CSV file with a title,author header".
- The file is read as UTF-8 with the `csv` module, so quoted fields with commas inside, like `"I, Robot"`, work. A leading byte-order mark (BOM), which some editors such as Excel add at the start of a file, is ignored.
- The first line must be exactly `title,author`. Otherwise: `shelf: error: FILE: expected the header title,author`, exit code 1.
- Each row prints the same line as `shelf add`: `Added #N [to-read] TITLE by AUTHOR`.
- At the end the command prints `Imported N books.` (or `Imported 1 book.`) and exits with 0.

### Errors (exit code 1, nothing saved)

- A missing or unreadable file: `shelf: error: cannot read FILE: <reason>`.
- A row that doesn't have exactly 2 fields, or has an empty title or author: `shelf: error: FILE line L: expected a title and an author`.
- Blank lines are skipped.

### Tests

- [x] Importing a 3-book CSV into an empty shelf gives the exact output lines, and `shelf list` shows the books with ids 1 to 3.
- [x] Imported ids continue after the books already on the shelf.
- [x] A quoted title with a comma (`"I, Robot"`) is imported in one piece.
- [x] A byte-order mark and blank lines are ignored.
- [x] A wrong header, an empty file, a missing file and bad rows each exit with 1, print the expected error, and leave the shelf file unchanged.
- [x] A header-only file prints `Imported 0 books.` and exits with 0.

**Done when** `python -m unittest` passes and a CSV with no duplicates imports correctly. Done: 43 tests pass.

## Task 2: Skip rows that are already on the shelf — done

### Behavior

- Before adding a row, the command checks its `(title, author)` pair, exactly as written, against the shelf and against the rows already added from this file.
- A duplicate isn't added. Instead it prints `Skipped duplicate: TITLE by AUTHOR (line L)`, in file order among the `Added` lines. The line number is there so you can find and fix the row in the CSV.
- When something was skipped, the summary becomes `Imported N books, skipped D duplicates.` When nothing was skipped, the Task 1 summary stays as it is.
- The exit code is 0 even when every row is a duplicate.

### Expected result with `books.csv` on an empty shelf

```text
Added #1 [to-read] A Wizard of Earthsea by Ursula K. Le Guin
Added #2 [to-read] Piranesi by Susanna Clarke
Skipped duplicate: A Wizard of Earthsea by Ursula K. Le Guin (line 4)
Added #3 [to-read] I, Robot by Isaac Asimov
Added #4 [to-read] A Psalm for the Wild-Built by Becky Chambers
Skipped duplicate: Piranesi by Susanna Clarke (line 7)
Added #5 [to-read] The Fifth Season by N. K. Jemisin
Imported 5 books, skipped 2 duplicates.
```

Running the same import again prints 7 `Skipped duplicate` lines and `Imported 0 books, skipped 7 duplicates.` It exits with 0 and the shelf still has 5 books.

### Tests

- [x] A row that matches a book already on the shelf is skipped and reported with its line number.
- [x] A row that repeats an earlier row in the same file is skipped.
- [x] The match is exact: `piranesi` against `Piranesi`, or the same title by another author, is imported as a new book.
- [x] Running the same import twice changes nothing the second time and exits with 0.
- [x] `books.csv` itself gives the output shown above.

**Done when** `python -m unittest` passes and importing `books.csv` twice leaves exactly 5 books on the shelf. Done: 48 tests pass, and importing `books.csv` twice by hand leaves 5 books.

Task 2 builds on Task 1 and changes the same file, so do them one after the other rather than in parallel.
