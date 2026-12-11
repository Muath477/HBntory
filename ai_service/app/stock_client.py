import os, httpx

API_URL = os.environ.get("API_URL", "http://api:5000")
API_KEY = os.environ.get("SERVICE_API_KEY", "")
TIMEOUT_SECONDS = 10

def call_stock_api(method, path, body=None):
    url = API_URL + path
    header = {"X-API-key": API_KEY}
    try:
        reply = httpx.request(method, url, json=body, headers=header, timeout=TIMEOUT_SECONDS)
    except httpx.HTTPError:
        return {"success": False, "error_type": "connection_error",
                "message": "The Service cannot be reached right now."}

    if reply.status_code == (404):
        return {"success": False, "error_type": "not_found",
                "message": reply.json().get("message", "Not found.")}

    if reply.status_code != 200:
        return {"success": False, "error_type": "api_error",
                "message": "The Service could not answer this request."}

    return {"success": True, "data": reply.json()}

def find_product_stock_by_branch(product_id):
    return call_stock_api("GET",
    f"/api/internal/stock/product/{product_id}")

def list_branch_stock(branch_name):
    return call_stock_api("GET",
        f"/api/internal/stock/branch/{branch_name}")

def check_shopping_list(items):
    return call_stock_api("POST",
        f"/api/internal/stock/check", {"items": items})
