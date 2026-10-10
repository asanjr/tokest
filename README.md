# tokest

Token counts are useful before sending a corpus through a model, but exact tokenizers are heavy. This utility keeps the estimate step local and pluggable so it can run in scripts, CI, or a pre-commit hook.

## What it does

- Walks a file or directory and estimates tokens per text file.
- Ships with two dependency-free heuristics: `heuristic-v1` counts word and punctuation runs; `chars-v1` uses a four-character average.
- Prints a per-file report or JSON for downstream tooling.
- Optionally records each run in SQLite and writes a consistent backup of that database.

## Usage

```sh
tokest docs/ --model heuristic-v1
tokest docs/ --model chars-v1 --json --top 10
tokest docs/ --db .tokest.sqlite --backup .tokest-backup.sqlite
```

Text output includes the model, root, file count, total tokens, and one row per file. `--top N` limits the listing to the largest files. JSON output mirrors the dataclass summary and includes character and line counts.

## Edge cases

- Binary files and unknown suffixes are skipped; the suffix list is intentionally small.
- Files are decoded as UTF-8 with replacement characters so a single bad byte does not stop the scan.
- Empty files report zero tokens and zero lines.
- `--backup` requires `--db`; the backup uses SQLite's online backup API.
- `--top` must be zero or greater.

## Development

Run the standard-library test suite:

```sh
python -m unittest discover -s tests -v
```

The package has no third-party dependencies. The SQLite cache stores one run row plus per-file totals; it is safe to delete at any time.
