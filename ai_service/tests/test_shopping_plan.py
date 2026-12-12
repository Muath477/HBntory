import json

from app import agent
from app.shopping_plan import build_shopping_plan

ITEMS = [
    {"product_id": "HB-LAP-1001", "quantity": 3},
    {"product_id": "HB-LAP-1002", "quantity": 2},
]
STOCK = {
    "full": [],
    "partial": [
        {"branch_name": "Paris", "missing": [
            {"product_id": "HB-LAP-1002", "needed": 2, "available": 0},
        ]},
        {"branch_name": "Lyon", "missing": [
            {"product_id": "HB-LAP-1001", "needed": 3, "available": 0},
        ]},
    ],
}


def test_shopping_plan_assigns_correct_skus_to_each_branch():
    assert build_shopping_plan(ITEMS, STOCK) == {
        "by_branch": {"Lyon": {"HB-LAP-1002": 2}, "Paris": {"HB-LAP-1001": 3}},
        "remaining": {},
    }


def test_shopping_plan_reports_quantities_still_missing():
    plan = build_shopping_plan(ITEMS, {"full": [], "partial": STOCK["partial"][:1]})
    assert plan["by_branch"] == {"Paris": {"HB-LAP-1001": 3}}
    assert plan["remaining"] == {"HB-LAP-1002": 2}


def test_agent_formats_shopping_plan_without_second_model_call(monkeypatch):
    reply = {"role": "assistant", "tool_calls": [{
        "id": "shopping-1",
        "function": {
            "name": "check_shopping_list",
            "arguments": json.dumps({"items": ITEMS}),
        },
    }]}
    responses = iter([reply])
    monkeypatch.setattr(agent, "request_model_message", lambda *args: next(responses))
    plan = build_shopping_plan(ITEMS, STOCK)
    monkeypatch.setattr(agent, "run_tool_by_name", lambda *args: {
        "success": True, "shopping_plan": plan,
    })

    result = agent.run_query(None, "test-model", "Which branches should I visit?")

    assert "Paris: HB-LAP-1001 × 3" in result["answer"]
    assert "Lyon: HB-LAP-1002 × 2" in result["answer"]
    assert result["tool_calls"] == [{"name": "check_shopping_list", "success": True}]
