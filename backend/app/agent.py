from typing import Optional, TypedDict

import psycopg
from langgraph.graph import END, START, StateGraph

from .config import MAX_RETRIES, TOP_K_TABLES
from .db import run_readonly
from .llm import generate_json
from .schema_index import retrieve_tables
from .validator import check_sql

PROMPT = """You write PostgreSQL queries for an e-commerce database.

Schema (only these tables are available):
{schema}

Question: {question}

Rules:
- Write exactly one SELECT statement. No semicolons, no comments.
- Use only the tables and columns in the schema above.
- Return only the columns the question asks for.
- If the question cannot be answered from this schema, return an empty string for sql.

Respond with JSON: {{"sql": "...", "explanation": "one or two sentences on how the query answers the question"}}"""

RETRY = """

Your previous query failed.
Previous SQL:
{sql}
Error:
{error}
Fix the query."""


class State(TypedDict, total=False):
    question: str
    tables: list
    schema: str
    sql: str
    explanation: str
    error: Optional[str]
    attempts: int
    columns: list
    rows: list


def retrieve(state):
    found = retrieve_tables(state["question"], TOP_K_TABLES)
    return {"tables": [name for name, _ in found], "schema": "\n\n".join(d for _, d in found)}


def generate(state):
    prompt = PROMPT.format(schema=state["schema"], question=state["question"])
    if state.get("error"):
        prompt += RETRY.format(sql=state["sql"], error=state["error"])
    out = generate_json(prompt)
    return {
        "sql": (out.get("sql") or "").strip().rstrip(";"),
        "explanation": out.get("explanation", ""),
        "attempts": state.get("attempts", 0) + 1,
        "error": None,
    }


def validate(state):
    if not state["sql"]:
        return {"error": "The question cannot be answered from the available tables."}
    return {"error": check_sql(state["sql"])}


def execute(state):
    try:
        columns, rows = run_readonly(state["sql"])
    except psycopg.Error as e:
        return {"error": str(e).strip()}
    return {"columns": columns, "rows": rows}


def can_retry(state):
    return bool(state["sql"]) and state["attempts"] <= MAX_RETRIES


def after_validate(state):
    if not state["error"]:
        return "execute"
    return "generate" if can_retry(state) else END


def after_execute(state):
    return "generate" if state.get("error") and can_retry(state) else END


# retrieve -> generate -> validate -> execute, looping back to generate when validation or execution fails.
graph = StateGraph(State)
graph.add_node("retrieve", retrieve)
graph.add_node("generate", generate)
graph.add_node("validate", validate)
graph.add_node("execute", execute)
graph.add_edge(START, "retrieve")
graph.add_edge("retrieve", "generate")
graph.add_edge("generate", "validate")
graph.add_conditional_edges("validate", after_validate, ["execute", "generate", END])
graph.add_conditional_edges("execute", after_execute, ["generate", END])
agent = graph.compile()


def answer(question):
    state = agent.invoke({"question": question})
    return {
        "question": question,
        "tables": state["tables"],
        "sql": state["sql"],
        "explanation": state["explanation"],
        "columns": state.get("columns", []),
        "rows": state.get("rows", []),
        "attempts": state["attempts"],
        "error": state.get("error"),
    }
