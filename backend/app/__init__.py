from flask import Flask
from flask_cors import CORS
from app.config import config
import os


def create_app() -> Flask:
    """Application factory — creates and configures the Flask app."""
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Ensure required directories exist
    os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(config.VECTOR_STORE_PATH, exist_ok=True)

    # Validate environment on startup
    config.validate()

    # Register blueprints
    from app.routes.upload import upload_bp
    from app.routes.search import search_bp

    app.register_blueprint(upload_bp, url_prefix="/api")
    app.register_blueprint(search_bp, url_prefix="/api")

    return app
