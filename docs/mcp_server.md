# Product MCP server

The MCP server is the bridge between the AI Query Service and the external Products API. It speaks the MCP protocol over Streamable HTTP at `http://product-mcp:8002/mcp` inside docker compose (not published on the host), using the official `mcp` package 2.3.0.

## Files

| File | Job |
|---|---|
| `product_mcp_server/app/main.py` | the MCP tools `list_products` and `get_product`, and `build_error_reply` |
| `product_mcp_server/app/product_client.py` | (Ahmed) `request_products_page`, `fetch_all_products` (walks every page), `fetch_one_product`, with a 5 second timeout |
| `product_mcp_server/tests/test_pagination.py` | (Aref) automated tests |

## Tools

| Tool | Input | Output on success |
|---|---|---|
| `list_products` | none | `{"success": true, "data": [{"sku", "name", "category", "unit_price", "discontinued"}, ...]}`: the whole catalog, discontinued products included and marked, prices in USD |
| `get_product` | `product_id`: the SKU, for example `HB-LAP-1001` (case does not matter) | `{"success": true, "data": {...}}` with every field the catalog has, including the supplier |

The list carries only what is needed to pick a product, so the model is not flooded with descriptions and tags; `get_product` gives the full details.

## Error handling

Every failure is an answer, never a crash: `{"success": false, "error_type": "...", "message": "..."}`.

| `error_type` | When |
|---|---|
| `invalid_input` | the product id is not a SKU (starts with a letter; letters, digits and dashes; 3 to 40 characters). This also blocks numeric ids such as `1` and text such as `?force_error=true` |
| `not_found` | the catalog answers 404 (the message names the path that was asked) |
| `api_error` | the catalog answers another error status (for example 503), sends something that is not a JSON object, or a list page without `results` or `count` |
| `connection_error` | the catalog cannot be reached within 5 seconds |

`fetch_all_products` asks for pages of 100 (`limit`, `offset`, `include_discontinued=true`) until it has `count` products, so the list stays complete when the catalog grows past one page.

## Manual test steps

1. Start the catalog: `docker compose up -d external-products-api`.
2. In `product_mcp_server/`, install and run the server on the host (it listens on 127.0.0.1 unless `MCP_HOST` is set, as compose does):
   `pip install -r requirements.txt`, then `PRODUCT_API_URL=http://localhost:5001 python -m app.main`
3. Open MCP Inspector (needs Node.js): `npx @modelcontextprotocol/inspector`, choose Streamable HTTP, connect to `http://localhost:8002/mcp`.
4. Call `list_products`, then `get_product` with `HB-LAP-1001`, `hb-old-1301`, `HB-XXX-0000` and `1`.
5. Stop the catalog (`docker compose stop external-products-api`) and call both tools again.

## Recorded results (real catalog, MCP Python client)

| Call | Result |
|---|---|
| list tools | `list_products` (no arguments) and `get_product` (`product_id`, required string) |
| `list_products` | success, 40 products, first `HB-MON-2102 24 inch Compact Monitor` |
| `get_product HB-LAP-1001` | success, `Holberton Student Laptop 14`, 799.0 USD, supplier `Holberton Tools Co.` |
| `get_product hb-old-1301` | success, `Legacy VGA Adapter`, `discontinued: true` (lower case accepted, discontinued still found) |
| `get_product HB-XXX-0000` | `not_found` |
| `get_product 1` | `invalid_input` |
| both tools with the catalog stopped | `connection_error`, "The Product API cannot be reached right now." |
| from another container in compose (`http://product-mcp:8002/mcp`) | both tools listed, 40 products with `HB-OLD-1301` marked discontinued, `hb-lap-1001` found, `HB-XXX-0000` not found, `1` invalid |

## Automated tests

`python -m pytest -q` in `product_mcp_server/` runs the tests for several catalog pages, an empty list, a product not found and the catalog being unreachable.
