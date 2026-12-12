import os
from urllib.parse import quote

import httpx

CATALOG_TIMEOUT_SECONDS = 3


class CatalogUnavailable(Exception):
    pass


def send_catalog_request(path, params=None):
    url = os.environ["PRODUCT_API_URL"] + path
    try:
        response = httpx.get(url, params=params, timeout=CATALOG_TIMEOUT_SECONDS)
    except httpx.HTTPError:
        raise CatalogUnavailable()

    if response.status_code not in (200, 404):
        raise CatalogUnavailable()

    return response


def fetch_catalog_products(limit=20, offset=0):
    response = send_catalog_request("/api/v1/products", {"limit": limit, "offset": offset})
    return response.json()


def fetch_catalog_product(product_id):
    if not product_id or not product_id.strip():
        return None
    path = "/api/v1/products/" + quote(product_id.strip(), safe="")
    response = send_catalog_request(path)
    if response.status_code == 404:
        return None
    return response.json()
