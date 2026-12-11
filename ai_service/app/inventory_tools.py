import os
from urllib.parse import quote

import httpx

from app.shopping_plan import build_shopping_plan


def tool_schema(name, description, properties):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
            },
        },
    }


PRODUCT_ID = {"type": "string", "description": "Exact catalog SKU, e.g. HB-LAP-1001."}
STOCK_TOOL_SCHEMAS = [
    tool_schema(
        "get_product_stock",
        "Find branches and available quantities for one product SKU.",
        {"product_id": PRODUCT_ID},
    ),
    tool_schema(
        "get_branch_stock",
        "List in-stock SKUs and quantities in the named branch.",
        {"branch_name": {"type": "string"}},
    ),
    tool_schema(
        "check_shopping_list",
        "Check which branches can supply all or part of a shopping list.",
        {"items": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "product_id": PRODUCT_ID,
                    "quantity": {"type": "integer", "minimum": 1, "maximum": 1000000},
                },
                "required": ["product_id", "quantity"],
            },
        }},
    ),
]


def stock_error(error_type, message):
    return {"success": False, "error_type": error_type, "message": message}


def request_stock(method, path, body=None):
    api_url = os.environ.get("API_URL", "").strip()
    api_key = os.environ.get("SERVICE_API_KEY", "")
    if not api_url or not api_key:
        return stock_error("stock_unavailable", "The stock service is not configured.")
    try:
        response = httpx.request(
            method,
            f"{api_url.rstrip('/')}/api/internal/stock/{path}",
            headers={"X-API-Key": api_key},
            json=body,
            timeout=5,
        )
    except httpx.RequestError:
        return stock_error("stock_unavailable", "The stock service could not be reached.")
    return read_stock_reply(response)


def read_stock_reply(response):
    if response.status_code == 404:
        return stock_error("not_found", "The requested branch was not found.")
    if response.status_code == 400:
        return stock_error("invalid_input", "The stock service rejected the request.")
    if response.status_code != 200:
        return stock_error("stock_unavailable", "The stock service could not answer.")
    try:
        data = response.json()
    except ValueError:
        return stock_error("invalid_response", "The stock service returned invalid JSON.")
    return {"success": True, "data": data}


def run_get_product_stock(arguments):
    product_id = arguments.get("product_id")
    if not isinstance(product_id, str) or not product_id.strip():
        return stock_error("invalid_input", "A product_id is required.")
    sku = quote(product_id.strip().upper(), safe="")
    return request_stock("GET", f"product/{sku}")


def run_get_branch_stock(arguments):
    name = arguments.get("branch_name")
    if not isinstance(name, str) or not name.strip():
        return stock_error("invalid_input", "A branch_name is required.")
    return request_stock("GET", f"branch/{quote(name.strip(), safe='')}")


def normalize_shopping_item(item):
    if not isinstance(item, dict):
        return None
    sku = item.get("product_id")
    quantity = item.get("quantity")
    if not isinstance(sku, str) or not sku.strip():
        return None
    if type(quantity) is not int or not 1 <= quantity <= 1_000_000:
        return None
    return {"product_id": sku.strip().upper(), "quantity": quantity}


def run_check_shopping_list(arguments):
    items = arguments.get("items")
    if not isinstance(items, list) or not items:
        return stock_error("invalid_input", "A non-empty shopping list is required.")
    normalized = [normalize_shopping_item(item) for item in items]
    if any(item is None for item in normalized):
        return stock_error("invalid_input", "Each item needs a SKU and a valid quantity.")
    result = request_stock("POST", "check", {"items": normalized})
    if result["success"]:
        result["shopping_plan"] = build_shopping_plan(normalized, result["data"])
    return result
