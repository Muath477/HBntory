import httpx
import os

PRODUCT_API_URL = os.environ.get("PRODUCT_API_URL", "http://localhost:5001")
CATALOG_TIMEOUT_SECONDS = 3


class CatalogUnavailable(Exception):
    pass


def send_catalog_request(path, params=None):
    url = PRODUCT_API_URL + path
    try:
        response =httpx.get(url, params=params, timeout=CATALOG_TIMEOUT_SECONDS)
    except httpx.HTTPError:
        raise CatalogUnavailable()

    if response.status_code not in (200, 404):
        raise CatalogUnavailable()

    return response


def fetch_catalop_products(limit=20, offset=0):
    response = send_catalog_request(path="/api/v1/products",params={limit, offset})
    
    return response.json()

def fetch_catalog_product(product_id):



def catalog_has_product():
