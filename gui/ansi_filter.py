"""
ANSI Escape Sequence Filter
"""

import re

ANSI_RE = re.compile(r"""
    \x1B  # ESC
    (?:   # 7-bit C1 Fe
        [@-Z\\-_]
    |     # CSI
        \[
        [0-?]*  # params
        [ -/]*  # intermediates
        [@-~]   # final
    )
""", re.VERBOSE)


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)
