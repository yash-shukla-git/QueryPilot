// Proxied through Next so the browser never needs the backend's address.
export async function POST(request) {
  const res = await fetch(`${process.env.BACKEND_URL}/api/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: await request.text(),
  });
  return new Response(await res.text(), {
    status: res.status,
    headers: { "Content-Type": "application/json" },
  });
}
