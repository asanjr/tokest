"""Unit tests for tokest heuristics, scanning, cache, and CLI."""
from __future__ import annotations

import io
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tokest import db
from tokest.cli import main
from tokest.core import build_summary, count_lines, estimate_file, get_heuristic


class HeuristicTests(unittest.TestCase):
    def test_word_and_punctuation_runs(self):
        self.assertEqual(get_heuristic("heuristic-v1").estimator("hello, world!"), 4)

    def test_character_average(self):
        self.assertEqual(get_heuristic("chars-v1").estimator("abcdefgh"), 2)

    def test_empty_file_has_zero_lines(self):
        self.assertEqual(count_lines(""), 0)
        self.assertEqual(count_lines("a\n"), 1)


class ScanTests(unittest.TestCase):
    def test_estimate_file_uses_relative_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "notes.txt"
            target.write_text("one two three", encoding="utf-8")
            estimate = estimate_file(target, "heuristic-v1", root)
            self.assertEqual(estimate.path, "notes.txt")
            self.assertEqual(estimate.tokens, 3)

    def test_build_summary_skips_unknown_suffixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("alpha beta", encoding="utf-8")
            (root / "b.bin").write_bytes(b"ignored")
            summary = build_summary(root, "heuristic-v1")
            self.assertEqual([item.path for item in summary.files], ["a.md"])
            self.assertEqual(summary.total_tokens, 2)


class CacheTests(unittest.TestCase):
    def test_record_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "doc.txt"
            source.write_text("cache me", encoding="utf-8")
            summary = build_summary(source, "heuristic-v1")
            conn = db.connect(root / "runs.sqlite")
            try:
                db.init_db(conn)
                run_id = db.record_run(conn, summary)
                self.assertGreater(run_id, 0)
                self.assertEqual(db.latest_run(conn), (str(source), "heuristic-v1", 2))
                db.backup_database(conn, root / "backup.sqlite")
            finally:
                conn.close()
            copied = sqlite3.connect(root / "backup.sqlite")
            try:
                total = copied.execute("SELECT COUNT(*) FROM file_totals").fetchone()[0]
                self.assertEqual(total, 1)
            finally:
                copied.close()


class CliTests(unittest.TestCase):
    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "doc.txt").write_text("hello world", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), "--model", "heuristic-v1", "--json"])
            self.assertEqual(code, 0)
            self.assertIn('"total_tokens": 2', buffer.getvalue())

    def test_backup_requires_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                main([tmp, "--backup", str(Path(tmp) / "copy.sqlite")])


if __name__ == "__main__":
    unittest.main()
