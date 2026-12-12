# Architecture

HBntory is an inventory platform for a retail company with several branches. Staff manage users and branch stock in a Backoffice. Anonymous visitors ask questions about products and stock in plain language, and an AI agent answers from real data.

## Services

| Service | Folder | Port | Responsibility | Owner |
|---|---|---|---|---|
| `mysql` | none (MySQL 8 image) | internal | Users, branches and stock quantities | Muath |
| `api` | `api/` | 5000 | Backoffice REST API: login, users, branches, stock, catalog list, and three read-only internal stock endpoints for the AI service | Muath (database foundation, app, branches), Ahmed (users, login), Aref (stock, catalog) |
| `backoffice-web` | `backoffice/` | 8081 | Backoffice pages: login, users and branches, stock | Ahmed (login), Muath (users and branches), Aref (stock) |
| `external-products-api` | `hbntory-products-api-main/` | 5001 | The provided read-only product catalog, used unchanged | provided |
| `product-mcp` | `product_mcp_server/` | 8002 (internal) | MCP server, the bridge between the AI and the catalog: `list_products`, `get_product` | Muath (tools), Ahmed (catalog client), Aref (tests) |
| `ai-service` | `ai_service/` | 8100 | AI Query Service: `POST /query`, the agent with its tools | Ahmed (loop), Muath (product tools), Aref (stock tools) |
| `client-web` | `client_web/` | 8080 | Public question page | Muath |

## How the services talk

```mermaid
flowchart LR
    visitor([Visitor]) -->|browser| client["client-web :8080"]
    staff([Staff]) -->|browser| backoffice["backoffice-web :8081"]
    client -->|"POST /query"| ai["ai-service :8100"]
    backoffice -->|"REST + JWT"| api["api :5000"]
    api --> mysql[("MySQL")]
    api -->|"HTTP, timeout"| catalog["external-products-api :5001"]
    ai -->|"MCP over Streamable HTTP"| mcp["product-mcp :8002 /mcp"]
    mcp -->|"HTTP, 5 s timeout"| catalog
    ai -->|"X-API-Key, read only"| api
    ai -->|"chat completions"| llm["LLM provider"]
```

- The AI service never touches the database. It reads products through the MCP server and stock through three internal endpoints of the api, protected by the `X-API-Key` header.
- The Backoffice api calls the catalog directly to check that a product exists and to list products for the stock page.
- Each visitor question is one independent REST request. No conversation is stored.
- The pages are served by nginx on their own ports, so the api and the AI service accept requests from the page origins (`http://localhost:8081` and `http://localhost:8080`).

## Which data lives where

| Data | Where | Why |
|---|---|---|
| Users, password hashes, roles, branches | MySQL | Local system data |
| Stock quantity per branch and product SKU | MySQL | Local system data; only the SKU links it to a product |
| Product name, description, price, category, supplier | External Products API only | The spec forbids storing product details locally |

## How the AI reaches products and stock

| Question needs | Tool | Path |
|---|---|---|
| The product list, or a SKU from a name | `list_products` | ai-service -> MCP -> catalog |
| One product's details | `get_product` | ai-service -> MCP -> catalog |
| Which branches hold a product | `get_product_stock` | ai-service -> `GET /api/internal/stock/product/{product_id}` |
| What one branch holds | `get_branch_stock` | ai-service -> `GET /api/internal/stock/branch/{branch_name}` |
| Which branches cover a shopping list | `check_shopping_list` | ai-service -> `POST /api/internal/stock/check` |

Details: [database.md](database.md), [mcp_server.md](mcp_server.md), [decisions.md](decisions.md).

## Integration contract between the slices

Every file has one owner. These names connect the slices and change only after telling the others:

| Provided by | Name | Used by | Contract |
|---|---|---|---|
| Muath, `app/database.py` | `Base`, `open_database_session` | every model, every route | models inherit `Base`; a route opens a session with `with open_database_session() as session:` |
| Muath, `app/models/__init__.py` | imports `User`, `Branch`, `Stock` | `init_db.py` (`create_all`) | the model files are `models/user.py`, `models/branch.py`, `models/stock.py` |
| Muath, `app/seeds/seed_branches.py` | `insert_starter_branches(session)` | Muath, `init_db.py` | runs first; adds Paris and Lyon only when there is no branch; no commit inside |
| Ahmed, `app/seeds/seed_admin.py` | `insert_admin_user(session)` | Muath, `init_db.py` | runs second; adds the admin only when missing; no commit inside |
| Aref, `app/seeds/seed_stock.py` | `insert_starter_stock(session)` | Muath, `init_db.py` | runs last; the branches are named `Paris` and `Lyon` |
| Muath, `app/models/branch.py` | `Branch.users`, `Branch.stocks` | Ahmed, Aref | `User` and `Stock` each define `branch = relationship(back_populates=...)` with `"users"` or `"stocks"` |
| every route file | a module-level `blueprint = Blueprint("<file name>", __name__)` with full paths such as `/api/stock` | Muath, `main.py` | `create_api_app` registers `auth`, `users`, `branches`, `products`, `stock`, `internal_stock` |
| Muath, `main.py` | error replies | everyone | call `abort(status_code, "message")` from Flask; the reply becomes `{error, message}` |
| Aref, `app/product_client.py` | `fetch_catalog_product(product_id)`, `fetch_catalog_products(limit, offset)`, `CatalogUnavailable` | `routes/stock.py`, `routes/products.py`, Muath's `main.py` | the product, or `None` when the SKU is unknown; raises `CatalogUnavailable`, which the app turns into 503 |
| Ahmed, `app/deps.py` | `get_logged_in_user(session)`, `require_admin_user(session)`, `require_common_user(session)`, `require_service_api_key()` | Muath, `routes/branches.py`; Aref, stock and products routes | plain functions called at the top of a route; they read the request headers, return the user, or call `abort(401)` / `abort(403)` |
| Ahmed, `product_mcp_server/app/product_client.py` | `fetch_all_products`, `fetch_one_product`, `ProductApiError` | Muath, MCP `main.py` | async; `ProductApiError` has `error_type` and `message` |
| Ahmed, `backoffice/api.js` and `style.css` | `sendRequestWithToken(method, path, body)`, `readLoginToken`, `clearLoginToken`, `goToPageByRole(role)` | Muath, `users.js` | `sendRequestWithToken` returns the `fetch` response and turns `body` into JSON |
| Muath, `ai_service/app/catalog_tools.py` | `CATALOG_TOOL_SCHEMAS`, `run_list_products(arguments)`, `run_get_product(arguments)` | Ahmed, `tools.py` | OpenAI function-tool schemas; each `run_` is a normal (not async) function that takes the model's arguments as a dict and returns `{success, data}` or `{success: false, error_type, message}` |
| Ahmed, `ai_service/app/main.py` | `POST /query` | Muath, `client_web/chat.js` | the page calls `http://localhost:8100/query`, so the AI service allows the origin `http://localhost:8080` (CORS); replies `{answer, tool_calls}` or `{error, message}` |
| Ahmed, `ai_service/requirements.txt` | packages | Muath's AI tools | must include `mcp==2.3.0` |

## MVP

First (all mandatory requirements): MySQL with users, branches and stock; login with hashed passwords and roles enforced in the api; admin user management; common-user stock add, remove and list for their own branch; MCP server with `list_products` and `get_product`; AI service answering the four question types; public question page; one-command start with docker compose; README and decision records.

Later, after the MVP works end to end: tests for every critical scenario, README polish, presentation rehearsal.

Only if time allows: streaming answers, stock movement history, branch creation from the UI, rate limiting on the public page.
