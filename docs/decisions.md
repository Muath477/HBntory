# Technical decisions

Each record: the option chosen, its main benefit, its main trade-off, and what was rejected.

## 1. Database: MySQL 8 with SQLAlchemy

- Chosen: MySQL 8 in docker compose, accessed with SQLAlchemy through PyMySQL; the tables are created from the models with `create_all`, with no extra migration tool.
- Benefit: SQLAlchemy supports MySQL officially, our data is relational (users and stock belong to branches), and MySQL 8 enforces the rules we need: `CHECK quantity >= 0`, unique branch and product pair, foreign keys.
- Trade-off: every indexed text column needs a fixed length, and `CHECK` needs MySQL 8.0.16 or later, so the image is pinned to `mysql:8`.
- Rejected: SQLite (allowed by the spec, but one file with weak handling of two writers at the same time); PostgreSQL (equally valid; the team chose MySQL).

## 2. Client Web Interface to AI service: REST

- Chosen: one `POST /query` request with `{question}`, answered with `{answer, tool_calls}`.
- Benefit: every question is independent and the spec does not require history, so one request and one response is enough; it is simple to test with curl.
- Trade-off: the visitor waits for the whole answer, with a waiting message, instead of seeing it appear word by word.
- Rejected: WebSocket (only pays off for streaming or a live chat, which the MVP does not need).

## 3. How the AI reads stock: read-only internal endpoints in the api

- Chosen: three endpoints in the api, protected by the `X-API-Key` header and called by the AI service.
- Benefit: stock rules and the database stay in one service; the AI service has no database password and can only read.
- Trade-off: stock answers need the api to be running.
- Rejected: extending our MCP server with stock tools (the MCP server would need database access or a second path into the api); MCP Toolbox for Databases (SQL access to the whole database and another container to configure).

## 4. AI service to MCP server: real MCP over Streamable HTTP

- Chosen: the official `mcp` package pinned to 2.3.0; the server exposes `/mcp` on port 8002 inside compose.
- Benefit: a standard protocol; any MCP client, such as MCP Inspector, discovers the tools and their arguments.
- Trade-off: the package API changed between version 1 and version 2, so the version is pinned.
- `list_products` returns five fields per product (SKU, name, category, price, discontinued) so the model can pick a product without reading every description; `get_product` returns every field.
- Rejected: plain REST (simpler but not MCP); stdio (the AI service would have to start the MCP server as a child process).

## 5. Backoffice reads the catalog directly

- Chosen: the api calls the external Products API itself, with a timeout.
- Benefit: the Backoffice does not depend on the MCP server, and the MCP server stays the bridge for the AI only, as the spec describes it.
- Trade-off: code that reads the catalog exists in the api and in the MCP server, but it is small.
- Rejected: the Backoffice going through the MCP server (the Backoffice would stop whenever the MCP server stops).

## 6. Backoffice: REST API plus plain HTML, CSS and JavaScript

- Chosen: the api returns JSON; each page is one HTML file and one JavaScript file served by nginx.
- Benefit: each page can be reviewed alone, and the same API serves the pages and the tests.
- Trade-off: rendering and token handling are written by hand in JavaScript, and the api must allow the page origin (CORS).
- Rejected: server-side rendering (mixes HTML into the API code).

## 7. Login: token with bcrypt-hashed passwords

- Chosen: passwords stored as bcrypt hashes (cost 12); login returns a signed JWT; every request loads the user again, so a soft-deleted user is refused at once.
- Benefit: bcrypt is slow and salted on purpose, so a stolen hash cannot be guessed quickly; plain SHA256 is fast and unsalted, so guessing is cheap.
- Trade-off: a token cannot be withdrawn before it expires, except by soft-deleting the user.
- Rejected: server sessions with cookies (need CSRF protection and session storage).

## 8. Model provider: Gemini through its OpenAI-compatible endpoint

- Chosen: the AI service uses the `openai` package against Gemini's OpenAI-compatible endpoint, set by `AI_BASE_URL`, `AI_MODEL` and `AI_API_KEY`, with a 30 second timeout.
- Benefit: tool calling works with the same chat format, and another compatible provider needs only new values in `.env`.
- Trade-off: Google marks this endpoint as beta, so a change on their side can break it.
- Rejected: the native Gemini SDK (a second way of calling the model for the same result).

## 9. Database user and settings added to the agreed list

- Chosen: the api logs in as a `hbntory` MySQL user with `MYSQL_PASSWORD`, not as root; `MCP_HOST` lets compose open the MCP server to the other containers while a manual run stays on 127.0.0.1; `API_URL`, `AI_BASE_URL` and `AI_MODEL` are the names compose passes to the AI service.
- Benefit: the api cannot drop or create databases, and the MCP server is not open on the network during a manual test.
- Trade-off: five names more than the list agreed in the plan; each teammate adds them to `.env` from `.env.example`.
- Rejected: building `DATABASE_URL` with the root password.

## 10. Backend framework: Flask

- Chosen: Flask for the api and the AI service, with one Blueprint per route file and SQLAlchemy sessions opened inside each route.
- Benefit: the team learned it this term, it is small, and the spec only requires SQLAlchemy, not a framework.
- Trade-off: no automatic request validation, so each route checks its JSON body itself; the MCP client is async, so the AI service calls it with `asyncio.run`.
- Rejected: FastAPI (validation and API docs built in, but new to most of the team).
