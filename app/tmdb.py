"""Everything that talks to TMDB.

This is the only module that knows what TMDB's JSON looks like. The rest of
the app gets plain dicts back, so a change at their end only lands here.
https://developer.themoviedb.org/reference/intro/getting-started
"""

from typing import Any, Optional

import requests

from .cache import TTLCache
from .config import Config

MAX_PAGE = 500  # TMDB rejects higher page numbers on discover/search
POSTER_SIZE = "w500"
BACKDROP_SIZE = "original"
PROFILE_SIZE = "w185"


class TMDBError(RuntimeError):
    """TMDB is unreachable or answered with an error status."""


class TMDBNotFound(TMDBError):
    """No such title or genre at TMDB. That is a 404 for us, not an outage."""


class TMDBClient:
    def __init__(self, config: type[Config] = Config):
        self.config = config
        self.cache = TTLCache(ttl=config.CACHE_TTL)
        self.session = requests.Session()
        if config.TMDB_ACCESS_TOKEN:
            self.session.headers["Authorization"] = f"Bearer {config.TMDB_ACCESS_TOKEN}"

    def _get(self, path: str, **params: Any) -> dict:
        if not self.config.has_credentials():
            raise TMDBError(
                "No TMDB credentials configured. Copy .env.example to .env and "
                "add your TMDB_ACCESS_TOKEN (or TMDB_API_KEY)."
            )

        params = {k: v for k, v in params.items() if v not in (None, "")}
        params.setdefault("language", self.config.TMDB_LANGUAGE)
        if not self.config.TMDB_ACCESS_TOKEN:
            params["api_key"] = self.config.TMDB_API_KEY

        key = path + "?" + "&".join(f"{k}={v}" for k, v in sorted(params.items()) if k != "api_key")
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        try:
            response = self.session.get(
                f"{self.config.TMDB_BASE_URL}{path}", params=params, timeout=10
            )
        except requests.RequestException as exc:
            raise TMDBError(f"Could not reach TMDB: {exc}") from exc

        if response.status_code == 401:
            raise TMDBError("TMDB rejected the API credentials (401).")
        if response.status_code == 404:
            raise TMDBNotFound(f"Not found on TMDB: {path}")
        if not response.ok:
            raise TMDBError(f"TMDB responded with HTTP {response.status_code}.")

        payload = response.json()
        self.cache.set(key, payload)
        return payload

    # -- genres ---------------------------------------------------------
    def genres(self, media_type: str) -> list[dict]:
        return self._get(f"/genre/{media_type}/list").get("genres", [])

    def genre_by_id(self, media_type: str, genre_id: int) -> Optional[dict]:
        return next((g for g in self.genres(media_type) if g["id"] == int(genre_id)), None)

    # -- listings -------------------------------------------------------
    def discover(self, media_type: str, genre_id: int, page: int = 1) -> dict:
        """A page of popular titles in one genre."""
        payload = self._get(
            f"/discover/{media_type}",
            with_genres=genre_id,
            page=max(1, min(int(page), MAX_PAGE)),
            sort_by="popularity.desc",
            include_adult="false",
            # Skip the long tail of entries with no votes; they rarely have artwork.
            **{"vote_count.gte": 20},
        )
        return self._listing(payload, media_type)

    def search(self, media_type: str, query: str, page: int = 1) -> dict:
        payload = self._get(
            f"/search/{media_type}", query=query, page=page, include_adult="false"
        )
        return self._listing(payload, media_type)

    def _listing(self, payload: dict, media_type: str) -> dict:
        return {
            "items": [self.normalise_item(r, media_type) for r in payload.get("results", [])],
            "page": payload.get("page", 1),
            "total_pages": min(payload.get("total_pages", 1), MAX_PAGE),
            "total_results": payload.get("total_results", 0),
        }

    # -- detail ---------------------------------------------------------
    def detail(self, media_type: str, tmdb_id: int) -> dict:
        """Full information about one title, in a single request."""
        payload = self._get(f"/{media_type}/{tmdb_id}", append_to_response="credits,videos")
        return self.normalise_detail(payload, media_type)

    # -- normalisation --------------------------------------------------
    def normalise_item(self, raw: dict, media_type: str) -> dict:
        """A TMDB list entry reduced to what a movie card needs."""
        date = raw.get("release_date") or raw.get("first_air_date") or ""
        return {
            "id": raw.get("id"),
            "media_type": media_type,
            "title": raw.get("title") or raw.get("name") or "Untitled",
            "year": date[:4] or None,
            "poster": self.image_url(raw.get("poster_path"), POSTER_SIZE),
            "rating": round(raw.get("vote_average") or 0, 1),
        }

    def normalise_detail(self, raw: dict, media_type: str) -> dict:
        date = raw.get("release_date") or raw.get("first_air_date") or ""
        credits = raw.get("credits") or {}
        runtimes = raw.get("episode_run_time") or []
        return {
            "id": raw.get("id"),
            "media_type": media_type,
            "title": raw.get("title") or raw.get("name") or "Untitled",
            "tagline": raw.get("tagline") or "",
            "overview": raw.get("overview") or "",
            "year": date[:4] or None,
            "poster": self.image_url(raw.get("poster_path"), POSTER_SIZE),
            "backdrop": self.image_url(raw.get("backdrop_path"), BACKDROP_SIZE),
            "genres": raw.get("genres") or [],
            "rating": round(raw.get("vote_average") or 0, 1),
            "vote_count": raw.get("vote_count") or 0,
            "runtime": raw.get("runtime") if media_type == "movie" else (runtimes[0] if runtimes else None),
            "status": raw.get("status") or "",
            "homepage": raw.get("homepage") or "",
            "cast": self._cast(credits),
            "directors": self._directors(credits, media_type, raw),
            "trailer_key": self._trailer_key(raw.get("videos") or {}),
        }

    def _cast(self, credits: dict, limit: int = 12) -> list[dict]:
        return [
            {
                "name": p.get("name"),
                "character": p.get("character") or "",
                "photo": self.image_url(p.get("profile_path"), PROFILE_SIZE),
            }
            for p in (credits.get("cast") or [])[:limit]
        ]

    def _directors(self, credits: dict, media_type: str, raw: dict) -> list[dict]:
        """Directors for a movie, creators for a series.

        TMDB puts series creators in created_by rather than the crew, so both
        sources are merged and de-duplicated by name.
        """
        found: dict[str, dict] = {}
        for person in raw.get("created_by") or []:
            found[person.get("name")] = {
                "name": person.get("name"),
                "job": "Creator",
                "photo": self.image_url(person.get("profile_path"), PROFILE_SIZE),
            }

        wanted = {"Director"} if media_type == "movie" else {"Director", "Executive Producer"}
        for person in credits.get("crew") or []:
            if person.get("job") in wanted and person.get("name") not in found:
                found[person.get("name")] = {
                    "name": person.get("name"),
                    "job": person.get("job"),
                    "photo": self.image_url(person.get("profile_path"), PROFILE_SIZE),
                }
        return list(found.values())[:6]

    def _trailer_key(self, videos: dict) -> Optional[str]:
        """The best YouTube trailer: official trailers beat teasers."""
        results = [v for v in (videos.get("results") or []) if v.get("site") == "YouTube"]
        if not results:
            return None
        rank = {"Trailer": 2, "Teaser": 1}
        return max(
            results, key=lambda v: (rank.get(v.get("type"), 0), bool(v.get("official")))
        ).get("key")

    def image_url(self, path: Optional[str], size: str) -> Optional[str]:
        return f"{self.config.TMDB_IMAGE_URL}/{size}{path}" if path else None


client = TMDBClient()
