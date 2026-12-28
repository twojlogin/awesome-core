#!/usr/bin/env python3
"""Safe README file naming for downloaded list READMEs."""

from pathlib import Path


def safe_readme_stem(owner, name):
    owner = str(owner or "").strip()
    name = str(name or "").strip()
    if not owner or not name:
        return None
    if owner in {".", ".."} or name in {".", ".."}:
        return None
    if "/" in owner or "\\" in owner or "/" in name or "\\" in name:
        return None
    stem = f"{owner}__{name}"
    if ".." in stem:
        return None
    return stem


def safe_readme_path(readme_dir, owner, name):
    stem = safe_readme_stem(owner, name)
    if stem is None:
        return None
    root = Path(readme_dir).resolve()
    path = (root / f"{stem}.md").resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None
    return path
