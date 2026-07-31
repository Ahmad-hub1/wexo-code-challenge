"""Application factory."""

from flask import Flask, jsonify, render_template, request, url_for
from werkzeug.exceptions import HTTPException

from .config import Config


def create_app(config: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)

    from . import genres as genre_catalogue
    from . import wishlist
    from .tmdb import TMDBError, TMDBNotFound
    from .views import api_bp, pages_bp

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    @app.context_processor
    def inject_globals():
        """Things every template needs, so the views don't have to pass them along."""

        def page_url(page: int) -> str:
            args = request.args.to_dict()
            args["page"] = page
            return url_for(request.endpoint, **(request.view_args or {}), **args)

        def current_media() -> str:
            if request.view_args and "media_type" in request.view_args:
                return request.view_args["media_type"]
            return request.args.get("media", "movie")

        return {
            "wishlist_count": wishlist.count(),
            "in_wishlist": wishlist.contains,
            "media_labels": genre_catalogue.MEDIA_LABELS,
            "accent_for": genre_catalogue.accent_for,
            "current_media": current_media(),
            "page_url": page_url,
        }

    # The API answers with JSON, the pages get the error template.
    def is_api_request() -> bool:
        return request.path.startswith("/api/")

    @app.errorhandler(TMDBNotFound)
    def handle_missing_title(error: TMDBNotFound):
        # An id nobody has is a wrong address, not a data provider that is down.
        if is_api_request():
            return jsonify({"error": "Not found"}), 404
        return render_template(
            "error.html",
            code=404,
            message="We could not find that title.",
            is_config_error=False,
        ), 404

    @app.errorhandler(TMDBError)
    def handle_tmdb_error(error: TMDBError):
        if is_api_request():
            return jsonify({"error": str(error)}), 502
        return render_template(
            "error.html",
            code="Data provider unavailable",
            message=str(error),
            is_config_error=not config.has_credentials(),
        ), 502

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        if is_api_request():
            return jsonify({"error": error.description}), error.code
        return render_template(
            "error.html", code=error.code, message=error.description, is_config_error=False
        ), error.code

    return app
