"""The wishlist, kept in the session.

Only the id and media type are stored. Titles and posters are looked up again
when the page is rendered, so the cookie stays small and nothing goes stale.
"""

from flask import session

SESSION_KEY = "wishlist"
MAX_ITEMS = 200


def _entries() -> list[dict]:
    return session.get(SESSION_KEY, [])


def _save(entries: list[dict]) -> None:
    session[SESSION_KEY] = entries[:MAX_ITEMS]


def all_entries() -> list[dict]:
    """Newest first."""
    return list(reversed(_entries()))


def contains(media_type: str, tmdb_id: int) -> bool:
    return any(e["media_type"] == media_type and e["id"] == int(tmdb_id) for e in _entries())


def toggle(media_type: str, tmdb_id: int) -> bool:
    """Add if missing, remove if present. Returns the new state."""
    if contains(media_type, tmdb_id):
        remove(media_type, tmdb_id)
        return False
    _save(_entries() + [{"media_type": media_type, "id": int(tmdb_id)}])
    return True


def remove(media_type: str, tmdb_id: int) -> None:
    _save([e for e in _entries() if not (e["media_type"] == media_type and e["id"] == int(tmdb_id))])


def count() -> int:
    return len(_entries())
