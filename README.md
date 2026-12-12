# HBntory - Inventory Management Platform

## Project overview

HBntory manages stock for a fictional retail company with several branches. Internal staff log in to a Backoffice: the admin manages users, and branch employees add, remove and check the stock of their own branch. Anyone can open a public page and ask questions about products and stock in plain language; an AI agent answers using only the external product catalog and the stock database. Product details are never stored locally.

## Team members

Each member owns a vertical slice, from the database to the pages and the AI tools:

- Muath Hassan Almutairi: database foundation (connection, table creation, startup), branches (model, starter data, routes), the MCP server tools, the AI product tools, the users and branches page, the client chat page, docker compose and documentation
- Ahmed Mamdouh Alrifai: users (model, admin starter data), password hashing, login and roles, user routes, the MCP catalog client, the AI agent loop, the login page
- Aref Mohammed Almashrafi: stock (model, starter data, routes and internal routes), the product list route, the AI stock tools, the stock page, the stock and MCP tests

## Architecture summary

| Service | Port | Role |
|---|---|---|
| `mysql` | internal | MySQL 8: users, branches, stock |
| `api` | 5000 | Backoffice REST API and read-only internal stock endpoints |
| `backoffice-web` | 8081 | Backoffice pages |
| `external-products-api` | 5001 | Provided read-only product catalog |
| `product-mcp` | 8002 (internal) | MCP server with `list_products` and `get_product` |
| `ai-service` | 8100 | `POST /query`, the AI agent |
| `client-web` | 8080 | Public question page |

Service diagram and data flow: [docs/architecture.md](docs/architecture.md).

## Setup instructions

Requirements: Docker with Docker Compose. Python 3.12 only to run tests outside Docker. Node.js only for the optional MCP Inspector check.

1. Copy the example settings: `cp .env.example .env`
2. Fill `.env`:

| Variable | Value |
|---|---|
| `MYSQL_ROOT_PASSWORD` | MySQL root password, letters and digits only |
| `MYSQL_PASSWORD` | password of the `hbntory` database user the api uses, letters and digits only |
| `SECRET_KEY` | a long random value: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `ADMIN_PASSWORD` | the password given to the `admin` user when the database is first created, 8 to 72 bytes (letters and digits) |
| `SERVICE_API_KEY` | a long random value, shared by the api and the AI service |
| `AI_BASE_URL` | the Gemini OpenAI-compatible endpoint: `https://generativelanguage.googleapis.com/v1beta/openai/` (keep the last `/`) |
| `AI_MODEL` | a Gemini model that supports tool calling, for example `gemini-4-hydrogen` |
| `AI_API_KEY` | your Gemini API key from Google AI Studio |

3. Start everything: `docker compose up --build`

## How to run each service

| Service | Command |
|---|---|
| Everything | `docker compose up --build` |
| MySQL only | `docker compose up mysql` |
| api and MySQL | `docker compose up --build api` |
| Products catalog only | `docker compose up --build external-products-api` |
| MCP server and the catalog | `docker compose up --build product-mcp` |
| AI service with what it needs | `docker compose up --build ai-service` |
| Backoffice pages | `docker compose up backoffice-web` |
| Public page | `docker compose up client-web` |

Logs of one service: `docker compose logs -f api`.

Tests, run outside Docker with Python 3.12:

```bash
(cd api && pip install -r requirements.txt && python -m pytest -q)
(cd ai_service && pip install -r requirements.txt && python -m pytest -q)
```

## How to initialize the database

Nothing to run by hand. When the `api` container starts, it waits until MySQL is healthy, then runs `python -m app.init_db` before the server starts. That command creates the tables from the models (`create_tables`, SQLAlchemy `create_all`) and inserts the starter data (`insert_starter_data`, which calls each owner's seed function): the `admin` user with the password from `ADMIN_PASSWORD`, at least two branches, and stock lines with real SKUs. Restarting never doubles the data. `create_all` never changes a table that already exists, so after a change to a model start again from an empty database: `docker compose down -v`, then `docker compose up --build`. Details: [docs/database.md](docs/database.md).

## How to access the Backoffice

Open http://localhost:8081 and log in. The admin (`admin` and `ADMIN_PASSWORD`) goes to the users page; a branch employee goes to the stock page of their branch. The API itself is at http://localhost:5000.

## How to use the Client Web Interface

Open http://localhost:8080, type a question and send it. No login is needed. Example questions:

- Give me details about product HB-LAP-1001.
- Which branch has stock of HB-KBD-4101?
- What products can I find in branch Lyon?
- If I want to buy 3 units of HB-LAP-1001 and 2 units of HB-KBD-4101, which branch or branches should I visit?

The same request without the page:

```bash
curl -X POST http://localhost:8100/query -H "Content-Type: application/json" -d '{"question": "Which branch has stock of HB-KBD-4101?"}'
```

The MCP tools and their manual test: [docs/mcp_server.md](docs/mcp_server.md).

## Main technical decisions

- Flask for the api and the AI service, MySQL 8 with SQLAlchemy, tables created from the models with `create_all`.
- REST between the page and the AI service, because each question is independent.
- A real MCP server over Streamable HTTP (official `mcp` package, pinned to 2.3.0) between the AI service and the catalog.
- The AI reads stock from three read-only api endpoints protected by `X-API-Key`; it has no database access.
- Passwords stored as bcrypt hashes; login with a signed token.

Each decision with its benefit, trade-off and rejected options: [docs/decisions.md](docs/decisions.md).

## Known limitations

- Answer quality and speed depend on the model in `.env`.
- The public page has no rate limit, so a public deployment would spend the model key freely.
- No conversation history: every question stands alone, as the spec allows.
- Branches are created by the starter data only; there is no screen to add one.

## Optional features implemented

None beyond the mandatory scope.
