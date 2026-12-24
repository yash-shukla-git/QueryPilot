# QueryPilot

Ask a question in plain English about an e-commerce database and get the SQL, a short explanation and the result rows.

## Stack

FastAPI, LangGraph, Gemini API, PostgreSQL with pgvector, Redis, Next.js, Docker Compose.

## Run

```
cp .env.example .env    # set GEMINI_API_KEY
docker compose up --build
```

- UI: http://localhost:3000
- API: `POST http://localhost:8000/api/query` with `{"question": "..."}`

## How it works

1. **Database.** 12 related tables (customers, addresses, suppliers, categories, products, inventory, coupons, orders, order_items, payments, shipments, reviews) with deterministic seed data: 200 customers, 60 products, 800 orders, 1601 order items.
2. **Schema index.** On startup the backend builds a text description of each table (comment, columns, foreign keys, check constraints), embeds it with `gemini-embedding-001` (768 dimensions) and stores it in a pgvector table.
3. **Agent.** A LangGraph graph with four nodes:
   - `retrieve`: embeds the question and takes the 6 nearest tables by cosine distance.
   - `generate`: Gemini (`gemini-3.5-flash-lite`, temperature 0) returns SQL and an explanation as JSON.
   - `validate`: sqlglot parses the SQL. It must be a single SELECT with no write nodes, no `SELECT INTO`, no row locks and no `pg_*` functions.
   - `execute`: runs the query. A validation or database error is sent back to `generate`, at most 2 retries.
4. **Execution limits.** Queries run as a Postgres role that only has SELECT on the business tables, with a 5 second statement timeout, and are wrapped in an outer `LIMIT 200`.
5. **Cache.** Successful answers are cached in Redis for one hour, keyed by the normalized question.

## Evaluation

`backend/eval/questions.json` has 10 questions, each with a hand-written reference query. The script runs the agent on each question (bypassing the cache) and compares its rows with the reference rows, ignoring row order and column order.

```
docker compose exec backend python -m eval.run
```

Result on 2026-12-24 with `gemini-3.5-flash-lite`: **10/10**, all on the first attempt.

## Limitations

- The eval set is small, written by the same person as the schema, and its questions name the columns to return. 10/10 here does not predict accuracy on vague or harder questions.
- No eval question needed a retry. The retry path was only checked by hand with a stubbed model response.
- Row comparison ignores order, so a wrong `ORDER BY` in a top-N question can pass when the same rows come back.
- Retrieval takes a fixed top 6 of 12 tables. A question that needs a table outside the top 6 fails, and this was not measured separately.
- Results are capped at 200 rows with no pagination, and the UI does not say when the cap was hit.
- The cache is exact-match on the normalized question and is not invalidated when data changes.
- No authentication or rate limiting. Database passwords in `docker-compose.yml` are for local use only.
- Single-turn only: no follow-up questions or conversation history.
- No automated tests besides the eval script.
