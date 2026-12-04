import os
import re
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field

from app.product_client import ProductApiError, fetch_all_products, fetch_one_product

ALLOWED_HOSTS = ["product-mcp:*", "localhost:*", "127.0.0.1:*"]
SKU_PATTERN = re.compile(r"^[A-Z][A-Z0-9-]{2,39}$")
LIST_FIELDS = ["sku", "name", "category", "unit_price", "discontinued"]
ProductId = Annotated[str, Field(description="The product SKU, for example HB-LAP-1001")]

product_server = MCPServer("hbntory-products")


def build_error_reply(error_type, message):
    return {"success": False, "error_type": error_type, "message": message}


def shorten_product_for_list(product):
    short_product = {}
    for field in LIST_FIELDS:
        short_product[field] = product.get(field)
    return short_product


@product_server.tool(description="List every product in the catalog with its SKU, name, category, "
                                 "price in USD and discontinued flag. One call returns the whole "
                                 "catalog.")
async def list_products() -> dict:
    try:
        products = await fetch_all_products()
    except ProductApiError as error:
        return build_error_reply(error.error_type, error.message)
    short_products = []
    for product in products:
        short_products.append(shorten_product_for_list(product))
    return {"success": True, "data": short_products}


@product_server.tool(description="Get all details of one product, including its supplier, "
                                 "from its SKU.")
async def get_product(product_id: ProductId) -> dict:
    product_id = product_id.strip().upper()
    if not SKU_PATTERN.match(product_id):
        return build_error_reply("invalid_input", "A product id is a SKU such as HB-LAP-1001.")
    try:
        product = await fetch_one_product(product_id)
    except ProductApiError as error:
        return build_error_reply(error.error_type, error.message)
    return {"success": True, "data": product}


if __name__ == "__main__":
    product_server.run(
        "streamable-http",
        host=os.environ.get("MCP_HOST", "127.0.0.1"),
        port=8002,
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=ALLOWED_HOSTS),
    )
