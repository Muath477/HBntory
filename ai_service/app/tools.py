from app.catalog_tools import (
    CATALOG_TOOL_SCHEMAS,
    run_get_product,
    run_list_products,
)

TOOL_SCHEMAS = list(CATALOG_TOOL_SCHEMAS)

TOOL_HANDLERS = {
    "list_products": run_list_products,
    "get_product": run_get_product,
}


def run_tool_by_name(name: str, arguments: dict) -> dict:
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        return {
            "success": False,
            "error_type": "unknown_tool",
            "message": "This tool is not available.",
        }
    if name == "get_product" and "product_id" not in arguments:
        sku = arguments.get("SKU") or arguments.get("sku")
        if isinstance(sku, str) and sku.strip():
            arguments = {"product_id": sku.strip()}

    return handler(arguments)
