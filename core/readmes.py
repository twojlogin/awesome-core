#!/usr/bin/env python3
"""Safe README file naming for downloaded list READMEs."""

import os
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
    root = os.path.realpath(str(readme_dir))
    fullpath = os.path.normpath(os.path.join(root, f"{stem}.md"))
    if not fullpath.startswith(root + os.sep):
        return None
    real = os.path.realpath(fullpath)
    if not real.startswith(root + os.sep) and real != root:
        return None
    return Path(real)
