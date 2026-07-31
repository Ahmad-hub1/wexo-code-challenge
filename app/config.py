"""Settings, read from the environment. See .env.example."""

import os


class Config:
    # Signs the session cookie that holds the wishlist.
    SECRET_KEY = os.environ.get("SECRET_KEY") or os.urandom(32).hex()
    SESSION_COOKIE_SAMESITE = "Lax"

    # TMDB accepts either a v4 bearer token (preferred) or a v3 api_key.
    TMDB_ACCESS_TOKEN = os.environ.get("TMDB_ACCESS_TOKEN", "").strip()
    TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()

    TMDB_BASE_URL = "https://api.themoviedb.org/3"
    TMDB_IMAGE_URL = "https://image.tmdb.org/t/p"
    TMDB_LANGUAGE = os.environ.get("TMDB_LANGUAGE", "en-US")

    CACHE_TTL = int(os.environ.get("CACHE_TTL", "900"))
    ROW_SIZE = int(os.environ.get("ROW_SIZE", "6"))

    @classmethod
    def has_credentials(cls) -> bool:
        return bool(cls.TMDB_ACCESS_TOKEN or cls.TMDB_API_KEY)
