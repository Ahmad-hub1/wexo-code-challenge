"""The endpoints the JavaScript calls: load more, and adding/removing wishlist items."""

from flask import Blueprint, jsonify, render_template, request

from .. import genres as genre_catalogue
from .. import wishlist
from ..config import Config
from ..tmdb import MAX_PAGE, client

api_bp = Blueprint("api", __name__, url_prefix="/api")

PAGE_SIZE = 20  # TMDB always returns 20 results per page


@api_bp.get("/genre/<any(movie, tv):media_type>/<int:genre_id>/items")
def genre_items(media_type: str, genre_id: int):
    """The next row of titles for the "Load more" button.

    Returns the cards already rendered from partials/card.html, so the card
    markup only exists in one place.
    """
    offset = max(request.args.get("offset", 0, type=int), 0)
    limit = min(max(request.args.get("limit", Config.ROW_SIZE, type=int), 1), PAGE_SIZE)

    # A row rarely lines up with a TMDB page, so fetch every page it spans.
    first_page = offset // PAGE_SIZE + 1
    last_page = (offset + limit - 1) // PAGE_SIZE + 1
    items: list[dict] = []
    total = 0
    for page in range(first_page, min(last_page, MAX_PAGE) + 1):
        result = client.discover(media_type, genre_id, page=page)
        total = result["total_results"]
        items.extend(result["items"])
        if not result["items"]:
            break

    start = offset - (first_page - 1) * PAGE_SIZE
    items = items[start : start + limit]
    accent = genre_catalogue.accent_for(media_type, genre_id)

    return jsonify(
        {
            "html": "".join(
                render_template("partials/card.html", item=item, accent=accent) for item in items
            ),
            "count": len(items),
            "next_offset": offset + len(items),
            "has_more": offset + len(items) < min(total, MAX_PAGE * PAGE_SIZE),
        }
    )


@api_bp.post("/wishlist/toggle")
def wishlist_toggle():
    payload = request.get_json(silent=True) or {}
    media_type, tmdb_id = payload.get("media_type"), payload.get("id")

    if media_type not in genre_catalogue.MEDIA_TYPES or not str(tmdb_id).isdigit():
        return jsonify({"error": "media_type must be movie or tv, id must be numeric"}), 400

    added = wishlist.toggle(media_type, int(tmdb_id))
    return jsonify({"in_wishlist": added, "count": wishlist.count()})
