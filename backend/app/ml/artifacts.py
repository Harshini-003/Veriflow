"""Atomic writes for trusted, local model artifacts."""

from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Callable

import joblib


def _replace(path: Path, write: Callable[[Path], Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=".pending-", delete=False) as handle:
        pending = Path(handle.name)
    try:
        write(pending)
        with pending.open("r+b") as handle:
            os.fsync(handle.fileno())
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def write_bundle(path: Path, bundle: dict[str, Any]) -> None:
    _replace(path, lambda pending: joblib.dump(bundle, pending, compress=3))


def write_summary(path: Path, summary: dict[str, Any]) -> None:
    _replace(path, lambda pending: pending.write_text(json.dumps(summary, indent=2), encoding="utf-8"))
