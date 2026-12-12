import os
from urllib.parse import quote

import httpx

PRODUCTS_PATH = "/api/v1/products"
PAGE_SIZE = 100
TIMEOUT_SECONDS = 3


class ProductApiError(Exception):
    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type
        self.message = message


def catalog_url() -> str:
    return os.environ.get("PRODUCT_API_URL", "http://localhost:5001")


async def request_catalog(client, path, *, params=None, product_lookup=False):
    try:
        response = await client.get(path, params=params)
        if product_lookup and response.status_code == 404:
            raise ProductApiError("not_found", "Product not found.")
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise ProductApiError(
            "catalog_unavailable", "The product catalog is unavailable right now."
        ) from error

    try:
        data = response.json()
    except ValueError as error:
        raise ProductApiError(
            "invalid_response", "The catalog returned an invalid response."
        ) from error

    if not isinstance(data, dict):
        raise ProductApiError(
            "invalid_response", "The catalog returned an unexpected response."
        )
    return data


async def request_products_page(client, offset):
    return await request_catalog(
        client,
        PRODUCTS_PATH,
        params={
            "limit": PAGE_SIZE,
            "offset": offset,
            "sort": "sku",
            "include_discontinued": "true",
        },
    )


async def fetch_all_products() -> list[dict]:
    products = []
    async with httpx.AsyncClient(base_url=catalog_url(), timeout=TIMEOUT_SECONDS) as client:
        while True:
            page = await request_products_page(client, offset=len(products))
            results = page.get("results")
            count = page.get("count")

            if (
                not isinstance(results, list)
                or type(count) is not int
                or count < 0
                or any(not isinstance(product, dict) for product in results)
            ):
                raise ProductApiError(
                    "invalid_response", "The catalog returned an invalid product page."
                )

            products.extend(results)
            if len(products) >= count:
                return products
            if not results:
                raise ProductApiError(
                    "invalid_response", "The catalog returned an incomplete product list."
                )


async def fetch_one_product(product_id: str) -> dict:
    path = f"{PRODUCTS_PATH}/{quote(product_id, safe='')}"
    async with httpx.AsyncClient(base_url=catalog_url(), timeout=TIMEOUT_SECONDS) as client:
        return await request_catalog(client, path, product_lookup=True)
