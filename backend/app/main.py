import hashlib
import json
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from functools import lru_cache

import redis
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from .agent import answer
from .config import CACHE_TTL, DAILY_LIMIT, RATE_LIMIT_PER_MINUTE, REDIS_URL
from .schema_index import dataset_preview, ensure_index

cache = redis.Redis.from_url(REDIS_URL, decode_responses=True)


@asynccontextmanager
async def lifespan(app):
    # Embed the table descriptions once, before the first request.
    ensure_index()
    yield


app = FastAPI(title="QueryPilot", lifespan=lifespan)


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


def client_ip(request):
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or request.client.host


def count_hit(key, ttl):
    # Fixed-window counter: the key expires on its own, so no cleanup is needed.
    count = cache.incr(key)
    if count == 1:
        cache.expire(key, ttl)
    return count


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/schema")
@lru_cache
def schema():
    return {"tables": dataset_preview()}


@app.post("/api/query")
def query(body: QueryRequest, request: Request):
    minute = int(time.time() // 60)
    if count_hit(f"rate:ip:{client_ip(request)}:{minute}", ttl=120) > RATE_LIMIT_PER_MINUTE:
        raise HTTPException(429, "Too many requests. Try again in a minute.")

    normalized = " ".join(body.question.lower().split())
    key = "query:" + hashlib.sha256(normalized.encode()).hexdigest()
    cached = cache.get(key)
    if cached:
        return {**json.loads(cached), "cached": True}

    # The daily cap protects the Gemini quota, so cache hits do not count.
    today = datetime.now(timezone.utc).date().isoformat()
    if count_hit(f"rate:day:{today}", ttl=2 * 86400) > DAILY_LIMIT:
        raise HTTPException(429, "Daily demo limit reached. Try again tomorrow.")

    result = answer(body.question)
    if not result["error"]:
        cache.setex(key, CACHE_TTL, json.dumps(result))
    return {**result, "cached": False}
