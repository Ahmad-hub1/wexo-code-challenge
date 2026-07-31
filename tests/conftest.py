"""Test fixtures.

The tests never touch the network: ``TMDBClient._get`` is replaced with a
fake that returns TMDB-shaped payloads. That keeps the suite fast, offline
and independent of anyone's API key, while still exercising every route,
template and normalisation path for real.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from app.tmdb import TMDBNotFound, client  # noqa: E402

# An id TMDB does not know, used to test the 404 path.
MISSING_ID = 99999999

MOVIE_GENRES = [
    {"id": 28, "name": "Action"},
    {"id": 35, "name": "Comedy"},
    {"id": 53, "name": "Thriller"},
    {"id": 10752, "name": "War"},
    {"id": 10749, "name": "Romance"},
    {"id": 18, "name": "Drama"},
    {"id": 80, "name": "Crime"},
    {"id": 99, "name": "Documentary"},
    {"id": 27, "name": "Horror"},
]

# Deliberately narrower than the movie list -- this mirrors TMDB, where
# series have no Thriller, Romance or Horror genre.
TV_GENRES = [
    {"id": 10759, "name": "Action & Adventure"},
    {"id": 35, "name": "Comedy"},
    {"id": 10768, "name": "War & Politics"},
    {"id": 18, "name": "Drama"},
    {"id": 80, "name": "Crime"},
    {"id": 99, "name": "Documentary"},
]


def _results(page: int, media_type: str) -> list[dict]:
    """20 TMDB-shaped list entries, uniquely numbered per page."""
    entries = []
    for index in range(20):
        number = (page - 1) * 20 + index
        entry = {
            "id": 1000 + number,
            "overview": f"Overview {number}",
            "poster_path": f"/poster{number}.jpg" if number % 7 else None,
            "vote_average": 7.5,
        }
        if media_type == "movie":
            entry["title"] = f"Movie {number}"
            entry["release_date"] = "2021-04-02"
        else:
            entry["name"] = f"Series {number}"
            entry["first_air_date"] = "2019-09-11"
        entries.append(entry)
    return entries


def fake_get(path: str, **params):
    if path == "/genre/movie/list":
        return {"genres": MOVIE_GENRES}
    if path == "/genre/tv/list":
        return {"genres": TV_GENRES}

    if path.startswith("/discover/") or path.startswith("/search/"):
        media_type = path.rsplit("/", 1)[-1]
        page = int(params.get("page", 1))
        return {
            "page": page,
            "results": _results(page, media_type),
            "total_pages": 62,
            "total_results": 1234,
        }

    # Detail: /movie/<id> or /tv/<id>
    parts = path.strip("/").split("/")
    if len(parts) == 2 and parts[0] in ("movie", "tv"):
        media_type, tmdb_id = parts[0], int(parts[1])
        if tmdb_id == MISSING_ID:
            raise TMDBNotFound(f"Not found on TMDB: {path}")
        payload = {
            "id": tmdb_id,
            "overview": "A very detailed overview.",
            "tagline": "Every second counts.",
            "poster_path": "/poster.jpg",
            "backdrop_path": "/backdrop.jpg",
            "genres": [{"id": 28 if media_type == "movie" else 10759, "name": "Action"}],
            "vote_average": 8.2,
            "vote_count": 4321,
            "status": "Released",
            "homepage": "https://example.com",
            "credits": {
                "cast": [
                    {"name": "Ada Lovelace", "character": "Herself", "profile_path": "/a.jpg"},
                    {"name": "Alan Turing", "character": "The Cryptographer", "profile_path": None},
                ],
                "crew": [
                    {"name": "Greta Director", "job": "Director", "profile_path": "/d.jpg"},
                    {"name": "Someone Else", "job": "Gaffer", "profile_path": None},
                ],
            },
            "videos": {
                "results": [
                    {"site": "YouTube", "type": "Teaser", "official": True, "key": "teaser123"},
                    {"site": "YouTube", "type": "Trailer", "official": True, "key": "trailer123"},
                    {"site": "Vimeo", "type": "Trailer", "official": True, "key": "nope"},
                ]
            },
        }
        if media_type == "movie":
            payload.update({"title": "Test Movie", "release_date": "2022-07-14", "runtime": 121})
        else:
            payload.update(
                {
                    "name": "Test Series",
                    "first_air_date": "2018-03-01",
                    "episode_run_time": [48],
                    "created_by": [{"name": "Show Runner", "profile_path": None}],
                }
            )
        return payload

    raise AssertionError(f"Unexpected TMDB path requested: {path}")


@pytest.fixture(autouse=True)
def stub_tmdb(monkeypatch):
    monkeypatch.setattr(client, "_get", fake_get)
    client.cache.clear()
    yield
    client.cache.clear()


@pytest.fixture
def app(monkeypatch):
    # Credentials are only consulted for error messaging -- the HTTP layer
    # itself is stubbed out above.
    monkeypatch.setattr(Config, "TMDB_ACCESS_TOKEN", "test-token")
    application = create_app()
    application.config.update(TESTING=True, SECRET_KEY="test-secret")
    return application


@pytest.fixture
def app_client(app):
    return app.test_client()
