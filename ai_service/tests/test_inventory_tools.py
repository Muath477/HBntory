import json

import httpx
import pytest

from app import inventory_tools
from app.tools import run_tool_by_name


@pytest.mark.parametrize(
    ("tool", "arguments", "method", "path", "body", "data"),
    [
        (
            "get_product_stock", {"product_id": "hb-lap-1001"}, "GET",
            "/api/internal/stock/product/HB-LAP-1001", None,
            [{"branch_name": "Paris", "quantity": 4}],
        ),
        (
            "get_branch_stock", {"branch_name": "New York"}, "GET",
            "/api/internal/stock/branch/New%20York", None,
            {"branch_name": "New York", "stock": []},
        ),
        (
            "check_shopping_list",
            {"items": [{"product_id": "hb-lap-1001", "quantity": 2}]},
            "POST", "/api/internal/stock/check",
            {"items": [{"product_id": "HB-LAP-1001", "quantity": 2}]},
            {"full": [{"branch_name": "Paris"}], "partial": []},
        ),
    ],
)
def test_stock_tool_calls_internal_api(monkeypatch, tool, arguments, method, path, body, data):
    monkeypatch.setenv("API_URL", "http://inventory.test/")
    monkeypatch.setenv("SERVICE_API_KEY", "test-key")

    def reply(request):
        assert request.headers["X-API-Key"] == "test-key"
        assert request.method == method
        assert request.url.raw_path.decode() == path
        assert (json.loads(request.content) if request.content else None) == body
        return httpx.Response(200, json=data)

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        monkeypatch.setattr(inventory_tools.httpx, "request", client.request)
        result = run_tool_by_name(tool, arguments)
        assert result["success"] and result["data"] == data
        if tool == "check_shopping_list":
            assert result["shopping_plan"] == {
                "by_branch": {"Paris": {"HB-LAP-1001": 2}}, "remaining": {},
            }


def test_invalid_shopping_quantity_is_rejected():
    result = run_tool_by_name(
        "check_shopping_list",
        {"items": [{"product_id": "HB-LAP-1001", "quantity": True}]},
    )
    assert result["error_type"] == "invalid_input"


def test_stock_tool_reports_unavailable_without_service_key(monkeypatch):
    monkeypatch.setenv("API_URL", "http://inventory.test")
    monkeypatch.delenv("SERVICE_API_KEY", raising=False)
    result = run_tool_by_name("get_product_stock", {"product_id": "HB-LAP-1001"})
    assert result["error_type"] == "stock_unavailable"
