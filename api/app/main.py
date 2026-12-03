from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.init_db import create_tables, insert_starter_data
from app.product_client import CatalogUnavailable
from app.routes import auth, branches, internal_stock, products, stock, users

BACKOFFICE_ORIGINS = ["http://localhost:8081", "http://127.0.0.1:8081"]
ERROR_CODE_FOR_STATUS = {400: "bad_request", 401: "unauthorized", 403: "forbidden",
                         404: "not_found", 503: "catalog_unavailable"}


@asynccontextmanager
async def prepare_database_on_startup(api_app):
    create_tables()
    insert_starter_data()
    yield


def build_error_response(status_code, message):
    error_code = ERROR_CODE_FOR_STATUS.get(status_code, "error")
    return JSONResponse(status_code=status_code, content={"error": error_code, "message": message})


async def reply_to_http_error(request, http_error):
    return build_error_response(http_error.status_code, str(http_error.detail))


async def reply_to_invalid_request(request, validation_error):
    first_error = validation_error.errors()[0]
    field_name = first_error["loc"][-1]
    return build_error_response(400, f"{field_name}: {first_error['msg']}")


async def reply_to_catalog_outage(request, catalog_error):
    message = "The product catalog is unavailable right now. Try again later."
    return build_error_response(503, message)


def create_api_app():
    api_app = FastAPI(title="HBntory API", lifespan=prepare_database_on_startup)
    api_app.add_middleware(CORSMiddleware, allow_origins=BACKOFFICE_ORIGINS,
                           allow_methods=["*"], allow_headers=["*"])
    api_app.add_exception_handler(HTTPException, reply_to_http_error)
    api_app.add_exception_handler(RequestValidationError, reply_to_invalid_request)
    api_app.add_exception_handler(CatalogUnavailable, reply_to_catalog_outage)
    for route_file in [auth, users, branches, products, stock, internal_stock]:
        api_app.include_router(route_file.router)
    return api_app


app = create_api_app()
