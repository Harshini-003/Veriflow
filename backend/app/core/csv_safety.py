"""Protect spreadsheet users when exporting untrusted text."""
from __future__ import annotations


def spreadsheet_safe(value: str) -> str:
    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value
