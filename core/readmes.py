#!/usr/bin/env python3
"""Safe README file naming for downloaded list READMEs."""

import re
from pathlib import Path

_SAFE_PART = re.compile(r"^[A-Za-z0-9_.-]+$")


def safe_readme_stem(owner, name):
    owner = str(owner or "").strip()
    name = str(name or "").strip()
    if not owner or not name:
        return None
    if not _SAFE_PART.fullmatch(owner) or not _SAFE_PART.fullmatch(name):
        return None
    if owner in {".", ".."} or name in {".", ".."}:
        return None
    return f"{owner}__{name}"


def safe_readme_path(readme_dir, owner, name):
    stem = safe_readme_stem(owner, name)
    if stem is None:
        return None
    root = Path(readme_dir).resolve()
    candidate = root / f"{stem}.md"
    path = candidate.resolve()
    if path.parent != root:
        return None
    try:
        path.relative_to(root)
    except ValueError:
        return None
    return path
