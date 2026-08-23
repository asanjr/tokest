"""Dataclass models and token heuristics for tokest."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)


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
