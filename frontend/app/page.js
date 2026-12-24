"use client";

import { useEffect, useState } from "react";

const EXAMPLES = [
  "Top 5 customers by total spending",
  "Monthly revenue in 2024",
  "Which products are below their reorder level?",
];

function DataTable({ columns, rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((name, i) => (
              <th key={i}>{name}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((value, j) => (
                <td key={j}>{value === null ? "NULL" : String(value)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Dataset() {
  const [tables, setTables] = useState([]);
  const [selected, setSelected] = useState("customers");

  useEffect(() => {
    fetch("/api/schema")
      .then((res) => (res.ok ? res.json() : { tables: [] }))
      .then((data) => setTables(data.tables))
      .catch(() => {});
  }, []);

  if (tables.length === 0) return null;
  const table = tables.find((t) => t.name === selected) || tables[0];

  return (
    <section className="dataset">
      <h2>What you can ask about</h2>
      <p className="meta">
        A sample e-commerce database with {tables.length} tables. Pick a table to see its columns and a few rows.
      </p>
      <div className="tabs">
        {tables.map((t) => (
          <button
            key={t.name}
            type="button"
            className={t.name === table.name ? "active" : ""}
            onClick={() => setSelected(t.name)}
          >
            {t.name}
          </button>
        ))}
      </div>
      <p className="meta">
        {table.description}. First {table.rows.length} rows shown.
      </p>
      <DataTable columns={table.columns} rows={table.rows} />
    </section>
  );
}

export default function Home() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [failure, setFailure] = useState("");
  const [loading, setLoading] = useState(false);

  async function ask(text) {
    setQuestion(text);
    setLoading(true);
    setFailure("");
    setResult(null);
    try {
      const res = await fetch("/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text }),
      });
      if (res.status === 503) throw new Error("Demo backend is being set up");
      if (res.status === 429) throw new Error("Rate limit reached. Please try again later.");
      if (!res.ok) throw new Error(`Request failed with status ${res.status}`);
      setResult(await res.json());
    } catch (e) {
      setFailure(e instanceof TypeError ? "Demo backend is being set up" : e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>QueryPilot</h1>
      <p className="subtitle">Ask a question about the e-commerce database in plain English.</p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. Top 5 customers by total spending"
        />
        <button disabled={loading || question.trim().length < 3}>{loading ? "Running" : "Ask"}</button>
      </form>
      <div className="examples">
        {EXAMPLES.map((text) => (
          <button key={text} type="button" disabled={loading} onClick={() => ask(text)}>
            {text}
          </button>
        ))}
      </div>

      {failure && <div className={failure === "Demo backend is being set up" ? "notice" : "error"}>{failure}</div>}

      {result && (
        <>
          {result.error && <div className="error">{result.error}</div>}

          {result.sql && (
            <>
              <h2>SQL</h2>
              <pre>{result.sql}</pre>
              <div className="meta">
                Tables retrieved: {result.tables.join(", ")} | attempts: {result.attempts}
                {result.cached ? " | served from cache" : ""}
              </div>
            </>
          )}

          {result.explanation && (
            <>
              <h2>Explanation</h2>
              <p>{result.explanation}</p>
            </>
          )}

          {!result.error && (
            <>
              <h2>Results ({result.rows.length} rows)</h2>
              <DataTable columns={result.columns} rows={result.rows} />
            </>
          )}
        </>
      )}

      <Dataset />
    </main>
  );
}
