import asyncio
import json
import os

from mcp import Client
from mcp.types import TextContent

MCP_SERVER_URL = os.environ["MCP_SERVER_URL"]
TOOL_TIMEOUT_SECONDS = 12


def read_product_reply(reply):
    failed_reply = {"success": False, "error_type": "api_error",
                    "message": "The product service could not answer this request."}
    if reply.is_error or not reply.content:
        return failed_reply
    first_block = reply.content[0]
    if not isinstance(first_block, TextContent):
        return failed_reply
    try:
        product_reply = json.loads(first_block.text)
    except ValueError:
        return failed_reply
    if not isinstance(product_reply, dict) or "success" not in product_reply:
        return failed_reply
    return product_reply


async def call_mcp_tool(tool_name, arguments):
    try:
        async with asyncio.timeout(TOOL_TIMEOUT_SECONDS):
            async with Client(MCP_SERVER_URL) as product_server:
                reply = await product_server.call_tool(tool_name, arguments)
    except Exception:
        message = "The product service cannot be reached right now."
        return {"success": False, "error_type": "connection_error", "message": message}
    return read_product_reply(reply)


def list_products_from_mcp():
    return asyncio.run(call_mcp_tool("list_products", {}))


def get_product_from_mcp(product_id):
    return asyncio.run(call_mcp_tool("get_product", {"product_id": product_id}))
