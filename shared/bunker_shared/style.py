"""Bloomberg.com Markets visual constants shared by every app.

These values are the single source of truth for the design language.
"""
from __future__ import annotations


COLORS: dict[str, str] = {
    "bg":        "#ffffff",
    "bg_alt":    "#f4f4f2",
    "ink":       "#0a0a0a",
    "muted":     "#666666",
    "rule":      "#e4e4e0",
    "accent":    "#fa5300",   # Bloomberg orange
    "up":        "#0a8754",
    "down":      "#c5283d",
    "header_bg": "#000000",
}

FONTS: dict[str, str] = {
    "serif": 'Georgia, "Times New Roman", serif',
    "sans":  'Inter, "Helvetica Neue", Arial, sans-serif',
    "tnum":  "tabular-nums",
}

PORT_PALETTE: dict[str, str] = {
    "Singapore": "#fa5300",
    "Rotterdam": "#1b4dd9",
    "Fujairah":  "#0a8754",
    "Houston":   "#7c3aed",
    "Panama":    "#c5283d",
    "Gibraltar": "#0891b2",
    "Algeciras": "#d97706",
    "Hong Kong": "#374151",
}
