"""HTTP API for the fresher job feed.

    GET /jobs?city=Pune&q=analyst[&fresher_only=false]  -> JSON array, newest first
    GET /health                                         -> {"status": "ok", "jobs_loaded": N}

Run locally:  flask --app jobfeed.api run
Production:   gunicorn jobfeed.api:app
"""
import os
from pathlib import Path

from flask import Flask, jsonify, request

from jobfeed.feed import load, search

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"
_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


def create_app(jobs=None, data_path=None):
    """Build the app. Pass `jobs` to serve an in-memory list (handy for tests)."""
    app = Flask(__name__)
    app.json.sort_keys = False
    if jobs is None:
        jobs = load(str(data_path or os.environ.get("JOBS_DATA_PATH") or DEFAULT_DATA_PATH))
    app.config["JOBS"] = jobs

    @app.after_request
    def allow_cross_origin(response):
        # Read-only public data, so any origin (e.g. the static frontend) may call it.
        response.headers["Access-Control-Allow-Origin"] = os.environ.get("CORS_ALLOW_ORIGIN", "*")
        response.headers["Vary"] = "Origin"
        return response

    @app.get("/health")
    def health():
        return jsonify(status="ok", jobs_loaded=len(app.config["JOBS"]))

    @app.get("/jobs")
    def jobs_endpoint():
        raw = request.args.get("fresher_only", "true").strip().lower()
        if raw not in _TRUE | _FALSE:
            return jsonify(error="fresher_only must be true or false"), 400
        results = search(
            app.config["JOBS"],
            city=request.args.get("city"),
            role_contains=request.args.get("q"),
            fresher_only=raw in _TRUE,
        )
        response = jsonify(results)
        response.headers["X-Total-Count"] = str(len(results))
        response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"
        return response

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="not found"), 404

    @app.errorhandler(405)
    def method_not_allowed(_):
        return jsonify(error="method not allowed"), 405

    return app


app = create_app()
