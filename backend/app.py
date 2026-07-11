"""
app.py
------
ContractIQ - AI Contract Risk Analyzer
Flask application entrypoint.

Run with:
    python app.py
"""

import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from config import Config
from utils.db import init_pool
from routes.auth_routes import auth_bp
from routes.contract_routes import contract_bp
from routes.chat_routes import chat_bp
from routes.dashboard_routes import dashboard_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Absolute path for uploads folder (relative to this file)
    base_dir = os.path.abspath(os.path.dirname(__file__))
    app.config["UPLOAD_FOLDER"] = os.path.join(base_dir, Config.UPLOAD_FOLDER)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # CORS - allow the frontend (served separately) to call the API
    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}})

    # Initialize MySQL connection pool
    init_pool()

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(contract_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(dashboard_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({"success": True, "message": "ContractIQ API is running."}), 200

    @app.errorhandler(404)
    def not_found(_e):
        return jsonify({"success": False, "message": "Resource not found."}), 404

    @app.errorhandler(413)
    def too_large(_e):
        return jsonify({"success": False, "message": "File is too large."}), 413

    @app.errorhandler(500)
    def server_error(_e):
        return jsonify({"success": False, "message": "Internal server error."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.APP_PORT, debug=Config.DEBUG)
