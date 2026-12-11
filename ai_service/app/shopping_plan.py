import re


def build_shopping_plan(items, stock):
    needed = {}
    for item in items:
        sku = item["product_id"]
        needed[sku] = needed.get(sku, 0) + item["quantity"]

    complete_branches = sorted(row["branch_name"] for row in stock["full"])
    if complete_branches:
        return {"by_branch": {complete_branches[0]: needed}, "remaining": {}}

    remaining = needed.copy()
    by_branch = {}
    for branch in sorted(stock["partial"], key=lambda row: row["branch_name"]):
        allocation = take_available_stock(branch, needed, remaining)
        if allocation:
            by_branch[branch["branch_name"]] = allocation
        if not any(remaining.values()):
            break
    return {
        "by_branch": by_branch,
        "remaining": {sku: amount for sku, amount in remaining.items() if amount},
    }


def take_available_stock(branch, needed, remaining):
    limited = {item["product_id"]: item["available"] for item in branch["missing"]}
    allocation = {}
    for sku, quantity in needed.items():
        amount = min(remaining[sku], limited.get(sku, quantity))
        if amount > 0:
            allocation[sku] = amount
            remaining[sku] -= amount
    return allocation


def format_shopping_plan(plan, question):
    arabic = bool(re.search(r"[\u0621-\u064a]", question))
    if plan["remaining"]:
        heading = (
            "المخزون المتاح ما يغطي القائمة كاملة."
            if arabic else "The available stock cannot cover the full list."
        )
    else:
        heading = (
            "تقدر تكمل القائمة من الفروع التالية."
            if arabic else "You can complete your list with these branches."
        )
    lines = [heading]
    for branch, items in plan["by_branch"].items():
        lines.append(f"- {branch}: {format_quantities(items)}")
    if plan["remaining"]:
        label = "الكميات المتبقية" if arabic else "Still needed"
        lines.append(f"- {label}: {format_quantities(plan['remaining'])}")
    return "\n".join(lines)


def format_quantities(items):
    return ", ".join(f"{sku} × {amount}" for sku, amount in items.items())
