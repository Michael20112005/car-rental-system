from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Flask


def create_app(config: dict | None = None) -> Flask:
    from flask import Flask

    from .api import api
    from .cli import register_commands
    from .config import load_config
    from .persistence.transactions import Database

    app = Flask(__name__)
    app.config.from_mapping(load_config(app.instance_path))
    if config is not None:
        app.config.update(config)

    path = Path(app.config["DATABASE_PATH"]).expanduser().resolve()
    app.extensions["database"] = Database(path)
    app.register_blueprint(api)
    register_commands(app)
    return app
