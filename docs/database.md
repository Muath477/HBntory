# Database

MySQL 8, accessed with SQLAlchemy 2 and the PyMySQL driver. The tables are created from the models with `create_all`. The database holds local data only: users, branches and stock quantities. Product names, descriptions, prices, images and other product details stay in the external Products API; a stock line keeps only the product SKU.

## Schema

```mermaid
erDiagram
    branches ||--o{ users : "has staff"
    branches ||--o{ stocks : "holds"
    branches {
        int id PK
        string name UK "50 characters"
        string address "255 characters"
        datetime created_at
    }
    users {
        int id PK
        string username UK "50 characters"
        string password_hash "bcrypt"
        string role "admin or common"
        int branch_id FK "required for common"
        bool is_deleted "soft delete"
        datetime created_at
        datetime updated_at
    }
    stocks {
        int id PK
        int branch_id FK
        string product_id "SKU from the Products API, 50 characters"
        int quantity "never below 0"
        datetime created_at
        datetime updated_at
    }
```

| Table | Constraint | Rule it enforces |
|---|---|---|
| `branches` | `uq_branches_name` | two branches cannot share a name |
| `users` | `uq_users_username` | a username is used once, deleted users included |
| `users` | `ck_users_role` | the role is `admin` or `common` |
| `users` | `ck_users_common_has_branch` | a common user always belongs to a branch |
| `users` | foreign key `branch_id` | the branch exists |
| `stocks` | `uq_stocks_branch_product` | one stock line per branch and product |
| `stocks` | `ck_stocks_quantity_not_negative` | a quantity never goes below zero |
| `stocks` | foreign key `branch_id` | stock belongs to a branch that exists |

Relationships in the models: a branch has many users (`Branch.users`, `User.branch`) and many stock lines (`Branch.stocks`, `Stock.branch`). The admin has no branch and no stock role. A soft-deleted user keeps its row (`is_deleted = true`), and the stock of its branch is not touched.

MySQL needs a fixed length on every text column with an index or a unique constraint, so `username`, `name` and `product_id` have one. `CHECK` constraints are enforced from MySQL 8.0.16, which is why compose uses the `mysql:8` image.

## Files

| File | Owner | Job |
|---|---|---|
| `api/app/database.py` | Muath | the engine, the shared `Base` and `open_database_session` (each route opens one session with `with` and it closes afterwards) |
| `api/app/models/__init__.py` | Muath | imports the three models so `create_all` knows every table |
| `api/app/models/branch.py` | Muath | `Branch` with its constraint and relationships |
| `api/app/models/user.py` | Ahmed | `User` with its constraints |
| `api/app/models/stock.py` | Aref | `Stock` with its constraints |
| `api/app/init_db.py` | Muath | `create_tables` and `insert_starter_data` |
| `api/app/seeds/seed_branches.py` | Muath | `insert_starter_branches` |
| `api/app/seeds/seed_admin.py` | Ahmed | `insert_admin_user` |
| `api/app/seeds/seed_stock.py` | Aref | `insert_starter_stock` |

## Initialization strategy

When the `api` container starts, `python -m app.init_db` runs `prepare_database` from `app/init_db.py` before the server starts:

1. `create_tables` runs SQLAlchemy `create_all` on the models. On an empty database it creates the three tables with every constraint; on an existing one it does nothing. It never changes a table that already exists, so after a model change the team tells the others and starts again from an empty development database.
2. `insert_starter_data` opens one session, calls the seed functions in order (`insert_starter_branches`, then `insert_admin_user`, then `insert_starter_stock`) and commits once. Each seed function adds rows only when they are missing, so a restart never doubles data or overwrites stock that employees changed. The admin password is stored as a bcrypt hash of `ADMIN_PASSWORD`, never in plain text.

Compose starts `api` only after MySQL answers its health check, so the first start on a clean machine does not fail while MySQL is still initializing.

To start again from an empty database: `docker compose down -v`, then `docker compose up --build`.

## Validation rules and where they live

| Rule | Where | Why there |
|---|---|---|
| quantity never negative | database `CHECK`, and the stock routes refuse it first | the database is the last guard even if a route has a bug |
| one line per branch and product | database unique constraint | two requests at the same moment cannot create two lines |
| a common user has exactly one branch | database `CHECK` and foreign key | no route can save a common user without a branch |
| quantity in a request is a positive integer | stock routes (`validate_stock_quantity`) | the user gets a clear message before any database work |
| the product exists in the Products API | stock routes, before saving | product data lives outside our database |
| the branch of a stock change comes from the login token | stock routes | a user cannot act on another branch by editing the request |

## Recorded checks (MySQL 8, inside the compose network)

Muath's files were run with Ahmed's and Aref's pushed models and seed functions, and stand-ins only for the routes they have not pushed yet, kept outside the repository.

| Check | Result |
|---|---|
| fresh database, api start | tables `branches`, `users`, `stocks` created by `create_all` with every constraint above |
| api restarted | starter data not doubled (1 user, 2 branches, 1 stock line with the stand-ins) |
| insert quantity -1 | refused: `Check constraint 'ck_stocks_quantity_not_negative' is violated` |
| same branch and product twice | refused: duplicate entry for `uq_stocks_branch_product` |
| stock for a branch that does not exist | refused: foreign key constraint fails |
| common user without a branch | refused: `ck_users_common_has_branch` |
| role `manager` | refused: `ck_users_role` |
| second user named `admin` | refused: duplicate entry |
