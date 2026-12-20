"""Small language helper. EN default, PL when AWESOME_LANG=pl."""

import os


def is_pl():
    return os.environ.get("AWESOME_LANG", "").lower().startswith("pl")
