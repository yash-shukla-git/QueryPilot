# QueryPilot

Ask a question in plain English about an e-commerce database and get the SQL, a short explanation and the result rows.

Live demo: https://frontend-seven-beige-u5tqaku8ey.vercel.app/

The backend runs on a free Render instance that sleeps when idle. The first question after a pause can take about a minute, and the page shows "Demo backend is being set up" until it wakes.

## Stack

FastAPI, LangGraph, Gemini API, PostgreSQL with pgvector, Redis, Next.js, Docker Compose.

## Run locally

```
cp .env.example .env    # set GEMINI_API_KEY and the two database passwords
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
6. **Rate limits.** 10 requests per minute per IP, and 300 uncached questions per day across all users (`RATE_LIMIT_PER_MINUTE`, `DAILY_LIMIT`). Both are counted in Redis.
7. **Dataset browser.** `GET /api/schema` returns each table's description, columns and a fixed sample of 5 rows, read through the read-only role. The page shows them under the question box so users can see what they can ask about.

## Deployment

The app is set up for Vercel (frontend), Render (backend), Neon (Postgres with pgvector) and Upstash (Redis).

- **Database:** `ADMIN_DSN=... READONLY_PASSWORD=... scripts/setup_db.sh` loads the schema, the seed data and the read-only role into a hosted Postgres.
- **Backend:** `render.yaml` builds `backend/Dockerfile`. It needs `GEMINI_API_KEY`, `ADMIN_DSN`, `READONLY_DSN` and `REDIS_URL`.
- **Frontend:** deploy with root directory `frontend` and set `BACKEND_URL`. While the backend is missing or asleep the page shows "Demo backend is being set up".

Checked on the live site on 2026-12-24: five eval questions (ids 2, 4, 43, 58, 63) sent through the Vercel URL returned the same rows as their reference queries, in about 6 seconds each, and a repeated question came back from the cache in about 1 second.

## Evaluation

`backend/eval/questions.json` has 100 questions, each with a hand-written reference query: 25 easy (one table), 30 medium (joins and grouping), 25 hard (multi-join, window functions, subqueries) and 20 vague (short, underspecified questions such as "Who are our best customers?").

A question passes when the agent's rows equal the reference rows, ignoring row order and column order, with numbers compared to 2 decimals. The run calls the agent directly, so the cache and rate limits are not involved.

```
docker compose run --rm -v "$PWD/backend:/srv" backend python -m eval.verify   # check the reference queries
docker compose run --rm -v "$PWD/backend:/srv" backend python -m eval.run      # resumes from eval/results.jsonl
```

`verify` runs every reference query and flags errors, empty results, NULLs, results cut by the row limit and ties at a `LIMIT` boundary. All 100 pass it. `run` retries Gemini 429, 500 and 503 responses and dropped connections with exponential backoff, and appends each result to `eval/results.jsonl` so a stopped run can resume.

### Results

Run on 2026-12-24 with `gemini-3.5-flash-lite`, against the local Docker database. Per-question output is in `backend/eval/results.jsonl`.

| Difficulty | Passed |
| --- | --- |
| Easy | 25/25 |
| Medium | 29/30 |
| Hard | 25/25 |
| Vague | 1/20 |
| **Overall** | **80/100** |

Three easy questions first failed because the connection to Gemini dropped before any SQL was generated. The runner was changed to retry dropped connections, and those three were rerun; all passed. No other question was rerun.

### Failure types

| Type | Count | Meaning |
| --- | --- | --- |
| Different columns | 10 | Returned more or other columns than the reference, for example adding email and id to a customer list |
| Different row count | 6 | Mostly a different cut-off: the agent answered "which is best" with `LIMIT 1` where the reference lists all groups, or the reverse |
| Different values | 2 | A different but defensible definition, for example delivery time from shipping instead of from order date |
| No SQL | 2 | The model declined "Which categories are underperforming?" and "Any bad products?" as unanswerable |

- 19 of the 20 failures are vague questions. They are scored against one interpretation, so most of these are disagreements about what was asked, not broken SQL.
- The one failure on a specified question (34, orders shipped to each city) joined `shipments` and so counted only orders that have a shipment.
- One question needed a retry and passed on the second attempt.
- Retrieval left out a table the reference uses in 2 questions (both vague, both failed). In both, `orders` was missing.

## Limitations

- All questions and reference queries were written by the same person as the schema. Easy, medium and hard questions name the columns to return, which makes them easier than real user questions.
- The strict match treats any extra column as a failure, so the vague score mostly measures ambiguity. Nothing checks whether those answers were reasonable.
- Row comparison ignores order, so a wrong `ORDER BY` passes when the same rows come back.
- The seed data is generated with modular arithmetic and has many tied values. Six questions whose answers depended on a tie were rewritten before the run (9, 58, 59, 73, 95, 99). The earlier 10/10 result included one of them.
- One run only. Temperature is 0 but the model is not fully deterministic, so the numbers can move by a few questions.
- Retrieval takes a fixed top 6 of 12 tables with no foreign-key expansion.
- Results are capped at 200 rows with no pagination, and the UI does not say when the cap was hit.
- The cache is exact-match on the normalized question and is not invalidated when data changes.
- The per-IP limit trusts the first `X-Forwarded-For` entry, which a client calling the backend directly can spoof. The daily cap is the real protection. There is no authentication.
- If Redis is unreachable the API returns an error instead of answering without cache.
- The backend holds the database owner connection string because it writes the schema embeddings at startup.
- Single-turn only: no follow-up questions or conversation history.
- No automated tests besides the eval scripts.
