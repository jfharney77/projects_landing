"""CORS must allow every method the API exposes to the dashboard's origins.

The frontend calls PATCH/PUT/DELETE for milestones and grouping rules; a
method missing from allow_methods fails the browser preflight and the UI
action silently does nothing (see CHANGELOG, 2026-09-13).
"""
from starlette.middleware.cors import CORSMiddleware

import main


def _cors_kwargs():
    for mw in main.app.user_middleware:
        if mw.cls is CORSMiddleware:
            return mw.kwargs
    raise AssertionError("CORSMiddleware not installed")


def test_all_route_methods_are_allowed_cross_origin():
    allowed = set(_cors_kwargs()["allow_methods"])
    used = set()
    for route in main.app.routes:
        if getattr(route, "path", "").startswith("/api/"):
            used |= set(getattr(route, "methods", set()) or set())
    used -= {"HEAD", "OPTIONS"}
    assert used <= allowed, f"not allowed by CORS: {sorted(used - allowed)}"


def test_origins_stay_restricted():
    kwargs = _cors_kwargs()
    assert "*" not in kwargs["allow_origins"]
    assert kwargs["allow_credentials"] is False
