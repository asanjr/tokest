"""Dataclass models, heuristics, and file scanning for tokest."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)
TEXT_SUFFIXES = {".py", ".md", ".txt", ".json", ".toml", ".yaml", ".yml", ".sh", ".sql"}


@dataclass(frozen=True)
class HeuristicSpec:
    """Metadata and callable for one token estimator."""

    name: str
    description: str
    estimator: Callable[[str], int]


@dataclass(frozen=True)
class FileEstimate:
    """Per-file token and size totals."""

    path: str
    characters: int
    lines: int
    tokens: int


@dataclass
class RunSummary:
    """Aggregate result for one scan."""

    root: str
    model: str
    files: list[FileEstimate] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return sum(item.tokens for item in self.files)

    @property
    def total_characters(self) -> int:
        return sum(item.characters for item in self.files)

    def as_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "model": self.model,
            "files": [
                {
                    "path": item.path,
                    "characters": item.characters,
                    "lines": item.lines,
                    "tokens": item.tokens,
                }
                for item in self.files
            ],
            "total_characters": self.total_characters,
            "total_tokens": self.total_tokens,
        }


def heuristic_v1(text: str) -> int:
    """Count word and punctuation runs as a lightweight token proxy."""
    return len(TOKEN_RE.findall(text))


def chars_v1(text: str) -> int:
    """Estimate tokens from a four-character average."""
    return (len(text) + 3) // 4


HEURISTICS = {
    "heuristic-v1": HeuristicSpec("heuristic-v1", "word and punctuation runs", heuristic_v1),
    "chars-v1": HeuristicSpec("chars-v1", "four-character average", chars_v1),
}


def get_heuristic(name: str) -> HeuristicSpec:
    """Return a registered heuristic or raise a clear error."""
    try:
        return HEURISTICS[name]
    except KeyError as exc:
        known = ", ".join(sorted(HEURISTICS))
        raise ValueError(f"unknown model {name!r}; choose one of: {known}") from exc


def count_lines(text: str) -> int:
    """Count logical lines without adding a phantom final line."""
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def estimate_file(path: Path, model: str, root: Path | None = None) -> FileEstimate:
    """Read one text file and estimate its tokens."""
    text = path.read_text(encoding="utf-8", errors="replace")
    display = path.relative_to(root).as_posix() if root else path.as_posix()
    return FileEstimate(display, len(text), count_lines(text), get_heuristic(model).estimator(text))


def iter_text_files(root: Path) -> Iterable[Path]:
    """Yield files with a known text suffix, skipping Git internals."""
    if root.is_file():
        yield root
        return
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts:
            continue
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            yield path


def build_summary(root: Path, model: str) -> RunSummary:
    """Scan a file or directory and return a dataclass summary."""
    get_heuristic(model)
    base = root if root.is_dir() else root.parent
    summary = RunSummary(root=str(root), model=model)
    for path in iter_text_files(root):
        summary.files.append(estimate_file(path, model, base))
    return summary
