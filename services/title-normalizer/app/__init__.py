import math
import os
import time

from flask import Flask

from app.routes import bp


def _ready_after_seconds(value) -> float:
    """Seconds before /readyz answers 200. Unset or empty means 0. Bad values raise at start."""
    seconds = float(value or 0)
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"READY_AFTER_SECONDS must be a finite number >= 0, got {value!r}")
    return seconds


def create_app(ready_after=None, clock=time.monotonic) -> Flask:
    app = Flask(__name__)
    # Read here, not at import: pdoc and pytest import this package.
    app.config["READY_AFTER"] = _ready_after_seconds(
        ready_after if ready_after is not None else os.environ.get("READY_AFTER_SECONDS")
    )
    app.config["CLOCK"] = clock
    app.config["STARTED_AT"] = clock()
    app.register_blueprint(bp)
    return app
