"""The nine genres from the brief, mapped onto what TMDB actually offers.

All nine exist for movies. The TV list is coarser: Action is called
"Action & Adventure", War is "War & Politics", and Thriller, Romance and
Horror simply do not exist. Those are skipped when browsing series.
"""

from typing import Optional

from .tmdb import client

MEDIA_TYPES = ("movie", "tv")
MEDIA_LABELS = {"movie": "Movies", "tv": "Series"}

# The accent colour gives each genre its own identity across the whole UI.
FEATURED_GENRES: list[dict] = [
    {"name": "Action", "tv_name": "Action & Adventure", "accent": "#ff4d6d", "emoji": "\U0001F4A5"},
    {"name": "Comedy", "tv_name": "Comedy", "accent": "#ffb703", "emoji": "\U0001F602"},
    {"name": "Thriller", "tv_name": None, "accent": "#7b5cff", "emoji": "\U0001F5E1"},
    {"name": "War", "tv_name": "War & Politics", "accent": "#8d9440", "emoji": "\U0001F396"},
    {"name": "Romance", "tv_name": None, "accent": "#ff5fa2", "emoji": "\U0001F495"},
    {"name": "Drama", "tv_name": "Drama", "accent": "#3fb8ff", "emoji": "\U0001F3AD"},
    {"name": "Crime", "tv_name": "Crime", "accent": "#00d6a4", "emoji": "\U0001F575"},
    {"name": "Documentary", "tv_name": "Documentary", "accent": "#ff8f3f", "emoji": "\U0001F30D"},
    {"name": "Horror", "tv_name": None, "accent": "#b026ff", "emoji": "\U0001F383"},
]

# For genres outside the curated nine, reachable via a detail page's chips.
_FALLBACK_ACCENTS = ["#ff4d6d", "#ffb703", "#7b5cff", "#3fb8ff", "#00d6a4", "#ff8f3f", "#b026ff"]


def featured_for(media_type: str) -> list[dict]:
    """The curated genres resolved to live TMDB ids, skipping any it lacks."""
    catalogue = {g["name"]: g["id"] for g in client.genres(media_type)}

    resolved = []
    for genre in FEATURED_GENRES:
        provider_name = genre["name"] if media_type == "movie" else genre["tv_name"]
        if provider_name in catalogue:
            resolved.append(
                {
                    "id": catalogue[provider_name],
                    "label": genre["name"],  # what we call it
                    "accent": genre["accent"],
                    "emoji": genre["emoji"],
                    "media_type": media_type,
                }
            )
    return resolved


def _curated(media_type: str, genre_id: int) -> Optional[dict]:
    return next((g for g in featured_for(media_type) if g["id"] == int(genre_id)), None)


def accent_for(media_type: str, genre_id: int) -> str:
    genre = _curated(media_type, genre_id)
    return genre["accent"] if genre else _FALLBACK_ACCENTS[int(genre_id) % len(_FALLBACK_ACCENTS)]


def emoji_for(media_type: str, genre_id: int) -> str:
    genre = _curated(media_type, genre_id)
    return genre["emoji"] if genre else "\U0001F3AC"


def label_for(media_type: str, genre_id: int) -> Optional[str]:
    """Display name, preferring our shorter labels over TMDB's."""
    genre = _curated(media_type, genre_id)
    if genre:
        return genre["label"]
    found = client.genre_by_id(media_type, genre_id)
    return found["name"] if found else None
