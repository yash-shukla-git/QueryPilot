// Proxied through Next so the browser never needs the backend's address.
export const maxDuration = 60;

const unavailable = () => Response.json({ error: "backend_unavailable" }, { status: 503 });

export async function POST(request) {
  if (!process.env.BACKEND_URL) return unavailable();
  let res;
  try {
    res = await fetch(`${process.env.BACKEND_URL}/api/query`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Forwarded-For": request.headers.get("x-forwarded-for") || "",
      },
      body: await request.text(),
      signal: AbortSignal.timeout(55000),
    });
  } catch {
    return unavailable();
  }
  // 502-504 is what a host returns while the backend is asleep or starting.
  if (res.status >= 502 && res.status <= 504) return unavailable();
  return new Response(await res.text(), {
    status: res.status,
    headers: { "Content-Type": "application/json" },
  });
}
