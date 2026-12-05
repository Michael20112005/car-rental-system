from flask import Flask

from .api import api
from .config import load_config


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(load_config())
    app.register_blueprint(api)
    return app
