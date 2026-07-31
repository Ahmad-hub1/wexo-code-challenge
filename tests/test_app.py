"""Tests for the routes and the behaviour the brief asks for."""

from app.cache import TTLCache


class TestFrontpage:
    def test_lists_the_nine_requested_genres(self, app_client):
        body = app_client.get("/").get_data(as_text=True)
        # One "See all" link per requested genre, checked by TMDB genre id.
        for genre_id in (28, 35, 53, 10752, 10749, 18, 80, 99, 27):
            assert f'href="/genre/movie/{genre_id}"' in body

    def test_shows_genre_title_and_total_count(self, app_client):
        body = app_client.get("/").get_data(as_text=True)
        assert "1,234 movies" in body

    def test_shows_only_a_few_movies_per_genre(self, app_client):
        body = app_client.get("/").get_data(as_text=True)
        # ROW_SIZE is 6, so the seventh title of the fixture page must not
        # be rendered on the frontpage.
        assert "Movie 5" in body
        assert "Movie 6" not in body

    def test_links_to_the_full_genre_listing(self, app_client):
        body = app_client.get("/").get_data(as_text=True)
        assert 'href="/genre/movie/28"' in body

    def test_series_tab_skips_genres_tmdb_has_no_equivalent_for(self, app_client):
        body = app_client.get("/?media=tv").get_data(as_text=True)
        assert "Series 0" in body
        # Thriller/Romance/Horror do not exist for TV; the page says so
        # instead of silently dropping them.
        assert "no series equivalent" in body


class TestGenrePage:
    def test_renders_title_count_and_titles(self, app_client):
        response = app_client.get("/genre/movie/28")
        body = response.get_data(as_text=True)
        assert response.status_code == 200
        assert "Action" in body
        assert "1,234 movies in this genre" in body
        assert "Movie 19" in body  # the full page of 20, not just a row

    def test_pagination_links_to_the_next_page(self, app_client):
        body = app_client.get("/genre/movie/28").get_data(as_text=True)
        assert "page=2" in body

    def test_second_page_shows_different_titles(self, app_client):
        body = app_client.get("/genre/movie/28?page=2").get_data(as_text=True)
        assert "Movie 20" in body

    def test_unknown_genre_is_404(self, app_client):
        assert app_client.get("/genre/movie/999999").status_code == 404


class TestDetailPage:
    def test_shows_every_field_the_brief_requires(self, app_client):
        body = app_client.get("/movie/550").get_data(as_text=True)
        assert "Test Movie" in body                    # title
        assert "A very detailed overview." in body     # description
        assert "2022" in body                          # release year
        assert "/w500/poster.jpg" in body              # cover
        assert "/original/backdrop.jpg" in body        # backdrop
        assert "Action" in body                        # genre
        assert "Ada Lovelace" in body                  # actor
        assert "Greta Director" in body                # director

    def test_offers_the_youtube_trailer(self, app_client):
        body = app_client.get("/movie/550").get_data(as_text=True)
        # The official Trailer wins over the Teaser, and Vimeo is ignored.
        assert 'data-trailer="trailer123"' in body

    def test_series_detail_uses_created_by(self, app_client):
        body = app_client.get("/tv/1396").get_data(as_text=True)
        assert "Test Series" in body
        assert "Show Runner" in body
        assert "Created by" in body

    def test_rejects_unknown_media_types(self, app_client):
        assert app_client.get("/book/550").status_code == 404

    def test_unknown_title_is_404_not_a_provider_error(self, app_client):
        assert app_client.get("/movie/99999999").status_code == 404


class TestWishlist:
    def test_add_then_list_then_remove(self, app_client):
        added = app_client.post(
            "/api/wishlist/toggle", json={"media_type": "movie", "id": 550}
        ).get_json()
        assert added == {"in_wishlist": True, "count": 1}

        body = app_client.get("/wishlist").get_data(as_text=True)
        assert "Test Movie" in body
        assert "1 title saved" in body

        removed = app_client.post(
            "/api/wishlist/toggle", json={"media_type": "movie", "id": 550}
        ).get_json()
        assert removed == {"in_wishlist": False, "count": 0}

        body = app_client.get("/wishlist").get_data(as_text=True)
        assert "Nothing saved yet" in body

    def test_detail_page_reflects_wishlist_state(self, app_client):
        app_client.post("/api/wishlist/toggle", json={"media_type": "movie", "id": 550})
        body = app_client.get("/movie/550").get_data(as_text=True)
        assert "On your wishlist" in body

    def test_invalid_payload_is_rejected(self, app_client):
        response = app_client.post(
            "/api/wishlist/toggle", json={"media_type": "book", "id": "abc"}
        )
        assert response.status_code == 400

    def test_empty_wishlist_page_renders(self, app_client):
        body = app_client.get("/wishlist").get_data(as_text=True)
        assert "Nothing saved yet" in body


class TestLoadMore:
    def test_returns_the_next_row_of_cards(self, app_client):
        data = app_client.get("/api/genre/movie/28/items?offset=6&limit=6").get_json()
        assert data["count"] == 6
        assert data["next_offset"] == 12
        assert data["has_more"] is True
        assert "Movie 6" in data["html"]
        assert "Movie 11" in data["html"]
        assert "Movie 12" not in data["html"]

    def test_spans_the_tmdb_page_boundary(self, app_client):
        # Offset 18 with limit 6 needs the last two entries of page 1 and the
        # first four of page 2.
        data = app_client.get("/api/genre/movie/28/items?offset=18&limit=6").get_json()
        assert data["count"] == 6
        assert "Movie 18" in data["html"]
        assert "Movie 23" in data["html"]

    def test_cards_carry_the_genre_accent_colour(self, app_client):
        data = app_client.get("/api/genre/movie/28/items?offset=6").get_json()
        assert "--accent: #ff4d6d" in data["html"]


class TestSearch:
    def test_finds_titles(self, app_client):
        body = app_client.get("/search?q=matrix").get_data(as_text=True)
        assert "Results for" in body
        assert "Movie 0" in body

    def test_empty_query_redirects_home(self, app_client):
        assert app_client.get("/search?q=  ").status_code == 302


class TestErrors:
    def test_unknown_page_renders_the_error_template(self, app_client):
        response = app_client.get("/no-such-page")
        assert response.status_code == 404
        assert "Back to the frontpage" in response.get_data(as_text=True)


class TestCache:
    def test_stores_and_returns_values(self):
        cache = TTLCache(ttl=60)
        cache.set("key", {"value": 42})
        assert cache.get("key") == {"value": 42}

    def test_forgets_expired_entries(self):
        cache = TTLCache(ttl=-1)  # expired the moment it is stored
        cache.set("key", "a")
        assert cache.get("key") is None

    def test_evicts_when_full(self):
        cache = TTLCache(ttl=60, max_entries=3)
        for index in range(5):
            cache.set(f"key{index}", index)
        assert len(cache._store) <= 3
