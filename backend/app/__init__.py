from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Flask


def create_app(config: dict | None = None) -> Flask:
    from flask import Flask
    from werkzeug.exceptions import HTTPException

    from .api import api
    from .api.errors import http_error, suppress_development_request_logs
    from .application.rental_facade import RentalFacade, utc_now
    from .application.report_creators import FinanceReportCreator, OccupancyReportCreator
    from .cli import register_commands
    from .config import load_config, valid_session_secret
    from .persistence.transactions import Database

    app = Flask(__name__)
    app.config.from_mapping(load_config(app.instance_path))
    if config is not None:
        app.config.update(config)
    if not valid_session_secret(app.secret_key):
        app.secret_key = None

    path = Path(app.config["DATABASE_PATH"]).expanduser().resolve()
    database = Database(path)
    app.extensions["database"] = database
    app.extensions["rental_facade"] = RentalFacade(database, app.config.get("RENTAL_CLOCK", utc_now))
    report_clock = app.config.get("REPORT_CLOCK", utc_now)
    app.extensions["occupancy_report_creator"] = OccupancyReportCreator(database, report_clock)
    app.extensions["finance_report_creator"] = FinanceReportCreator(database, report_clock)
    app.register_blueprint(api)
    app.register_error_handler(HTTPException, http_error)
    suppress_development_request_logs()
    register_commands(app)
    return app
