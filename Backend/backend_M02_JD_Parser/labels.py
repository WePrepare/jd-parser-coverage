"""The key a label is compared under, everywhere in this module."""

from __future__ import annotations

import re

from ai_core.concepts import normalise_alias as _normalise

#: "C++" and "C#" are languages of their own, and the shared normaliser drops the signs that say so: both came
#: out as "c", so a posting asking for C++ was given C questions (26 December). Spelled out before it runs.
_PLUS_PLUS = re.compile(r"(?<![A-Za-z0-9])([A-Za-z])\+\+")
_SHARP = re.compile(r"(?<![A-Za-z0-9])([A-Za-z])#")


def normalise_alias(label: str) -> str:
    """`ai_core`'s key for a label, with "C++" as "c plus plus" and "C#" as "c sharp"."""
    return _normalise(_SHARP.sub(r"\1 sharp ", _PLUS_PLUS.sub(r"\1 plus plus ", label)))


__all__ = ["normalise_alias"]
