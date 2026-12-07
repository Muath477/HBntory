from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from app.init_db import create_tables, insert_starter_data
from app.product_client import CatalogUnavailable
from app.routes import auth, branches, internal_stock, products, stock, users

BACKOFFICE_ORIGINS = ["http://localhost:8081", "http://127.0.0.1:8081"]
ERROR_CODE_FOR_STATUS = {400: "bad_request", 401: "unauthorized", 403: "forbidden",
                         404: "not_found", 503: "catalog_unavailable"}


def prepare_database_on_startup():
    create_tables()
    insert_starter_data()


def build_error_response(status_code, message):
    error_code = ERROR_CODE_FOR_STATUS.get(status_code, "error")
    return jsonify({"error": error_code, "message": message}), status_code


def reply_to_http_error(http_error):
    return build_error_response(http_error.code, http_error.description)


def reply_to_catalog_outage(catalog_error):
    message = "The product catalog is unavailable right now. Try again later."
    return build_error_response(503, message)


def allow_backoffice_origin(response):
    origin = request.headers.get("Origin")
    if origin in BACKOFFICE_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE"
    return response


def create_api_app():
    api_app = Flask(__name__)
    api_app.register_error_handler(HTTPException, reply_to_http_error)
    api_app.register_error_handler(CatalogUnavailable, reply_to_catalog_outage)
    api_app.after_request(allow_backoffice_origin)
    for route_file in [auth, users, branches, products, stock, internal_stock]:
        api_app.register_blueprint(route_file.blueprint)
    prepare_database_on_startup()
    return api_app


app = create_api_app()
