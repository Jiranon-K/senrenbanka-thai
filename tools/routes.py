#!/usr/bin/env python3
from __future__ import annotations

COMMON = "Common"
ROUTE_KEYWORDS = (("芳乃", "Yoshino"), ("茉子", "Mako"), ("ムラサメ", "Murasame"), ("レナ", "Lena"),
                  ("サブ", "Sub"))
ROUTES = (COMMON, *(route for _, route in ROUTE_KEYWORDS))
COMMON_CHAPTERS_NAMING_A_HEROINE = ("006・", "007・")


def route_of(name: str) -> str:
    if name.startswith(COMMON_CHAPTERS_NAMING_A_HEROINE):
        return COMMON
    return next((route for keyword, route in ROUTE_KEYWORDS if keyword in name), COMMON)
