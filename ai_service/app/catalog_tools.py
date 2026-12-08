from app.product_client import get_product_from_mcp, list_products_from_mcp

CATALOG_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_products",
            "description": "List every catalog product with its SKU, name and price.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_product",
            "description": "Get all details of one product, including its supplier, from its SKU.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string",
                                   "description": "The product SKU, for example HB-LAP-1001"},
                },
                "required": ["product_id"],
            },
        },
    },
]


def run_list_products(arguments):
    return list_products_from_mcp()


def run_get_product(arguments):
    if not isinstance(arguments, dict):
        arguments = {}
    product_id = arguments.get("product_id")
    if not isinstance(product_id, str):
        message = "get_product needs a product_id such as HB-LAP-1001."
        return {"success": False, "error_type": "invalid_input", "message": message}
    return get_product_from_mcp(product_id)
