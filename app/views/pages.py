"""HTML routes: frontpage, genre listing, detail, wishlist, search."""

from concurrent.futures import ThreadPoolExecutor

from flask import Blueprint, abort, redirect, render_template, request, url_for

from .. import genres as genre_catalogue
from .. import wishlist
from ..config import Config
from ..tmdb import TMDBError, client

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def frontpage():
    media_type = request.args.get("media", "movie")
    if media_type not in genre_catalogue.MEDIA_TYPES:
        media_type = "movie"

    def load_row(genre: dict) -> dict:
        result = client.discover(media_type, genre["id"], page=1)
        return {
            **genre,
            "items": result["items"][: Config.ROW_SIZE],
            "total_results": result["total_results"],
            "has_more": result["total_results"] > Config.ROW_SIZE,
        }

    # Nine genres, nine independent calls -- fetched in parallel so a cold
    # render is a fraction of the ~3s it takes one after another.
    with ThreadPoolExecutor(max_workers=9) as pool:
        rows = list(pool.map(load_row, genre_catalogue.featured_for(media_type)))

    return render_template(
        "frontpage.html",
        media_type=media_type,
        rows=rows,
        row_size=Config.ROW_SIZE,
        # Named rather than silently dropped.
        unavailable=[
            g["name"]
            for g in genre_catalogue.FEATURED_GENRES
            if media_type == "tv" and not g["tv_name"]
        ],
    )


@pages_bp.route("/genre/<any(movie, tv):media_type>/<int:genre_id>")
def genre(media_type: str, genre_id: int):
    label = genre_catalogue.label_for(media_type, genre_id)
    if label is None:
        abort(404)

    result = client.discover(media_type, genre_id, page=request.args.get("page", 1, type=int))
    return render_template(
        "genre.html",
        media_type=media_type,
        genre={
            "id": genre_id,
            "label": label,
            "accent": genre_catalogue.accent_for(media_type, genre_id),
            "emoji": genre_catalogue.emoji_for(media_type, genre_id),
        },
        result=result,
        pagination=_pagination(result["page"], result["total_pages"]),
    )


@pages_bp.route("/<any(movie, tv):media_type>/<int:tmdb_id>")
def detail(media_type: str, tmdb_id: int):
    item = client.detail(media_type, tmdb_id)
    return render_template(
        "detail.html",
        item=item,
        accent=genre_catalogue.accent_for(media_type, item["genres"][0]["id"])
        if item["genres"]
        else "#7b5cff",
        is_wishlisted=wishlist.contains(media_type, tmdb_id),
    )


@pages_bp.route("/wishlist")
def wishlist_page():
    items = []
    for entry in wishlist.all_entries():
        try:
            items.append(client.detail(entry["media_type"], entry["id"]))
        except TMDBError:
            continue  # a title TMDB no longer serves must not break the page
    return render_template("wishlist.html", items=items)


@pages_bp.route("/search")
def search():
    query = (request.args.get("q") or "").strip()
    if not query:
        return redirect(url_for("pages.frontpage"))

    media_type = request.args.get("media", "movie")
    if media_type not in genre_catalogue.MEDIA_TYPES:
        media_type = "movie"

    result = client.search(media_type, query, page=request.args.get("page", 1, type=int))
    return render_template(
        "search.html",
        query=query,
        media_type=media_type,
        result=result,
        pagination=_pagination(result["page"], result["total_pages"]),
    )


def _pagination(current: int, total: int, window: int = 2) -> dict:
    """First page, last page and a window around the current one.

    None marks a gap and is rendered as an ellipsis.
    """
    if total <= 1:
        return {"pages": [], "current": current, "total": total}

    numbers = {1, total}
    numbers.update(range(max(1, current - window), min(total, current + window) + 1))

    pages = []
    previous = 0
    for number in sorted(numbers):
        if previous and number - previous > 1:
            pages.append(None)
        pages.append(number)
        previous = number
    return {"pages": pages, "current": current, "total": total}
