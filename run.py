"""Development entry point: ``python run.py``.

Loads .env before the app package is imported, so Config sees the variables.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load the .env sitting next to this file, so the server can be started from
# any working directory.
load_dotenv(Path(__file__).with_name(".env"))

from app import create_app  # noqa: E402  (import after load_dotenv on purpose)

app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "1") == "1",
    )
