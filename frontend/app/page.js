"use client";

import { useState } from "react";

const EXAMPLES = [
  "Top 5 customers by total spending",
  "Monthly revenue in 2024",
  "Which products are below their reorder level?",
];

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
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      {result.columns.map((name, i) => (
                        <th key={i}>{name}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.rows.map((row, i) => (
                      <tr key={i}>
                        {row.map((value, j) => (
                          <td key={j}>{value === null ? "NULL" : String(value)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </main>
  );
}
