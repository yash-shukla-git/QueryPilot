import hashlib
import json
from contextlib import asynccontextmanager

import redis
from fastapi import FastAPI
from pydantic import BaseModel, Field

from .agent import answer
from .config import CACHE_TTL, REDIS_URL
from .schema_index import ensure_index

cache = redis.Redis.from_url(REDIS_URL, decode_responses=True)


@asynccontextmanager
async def lifespan(app):
    ensure_index()
    yield


app = FastAPI(title="QueryPilot", lifespan=lifespan)


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/query")
def query(body: QueryRequest):
    normalized = " ".join(body.question.lower().split())
    key = "query:" + hashlib.sha256(normalized.encode()).hexdigest()
    cached = cache.get(key)
    if cached:
        return {**json.loads(cached), "cached": True}
    result = answer(body.question)
    if not result["error"]:
        cache.setex(key, CACHE_TTL, json.dumps(result))
    return {**result, "cached": False}
