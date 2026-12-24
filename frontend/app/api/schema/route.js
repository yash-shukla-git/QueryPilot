export const dynamic = "force-dynamic";
export const maxDuration = 60;

export async function GET() {
  if (!process.env.BACKEND_URL) return Response.json({ tables: [] }, { status: 503 });
  try {
    const res = await fetch(`${process.env.BACKEND_URL}/api/schema`, { signal: AbortSignal.timeout(55000) });
    if (!res.ok) return Response.json({ tables: [] }, { status: 503 });
    return Response.json(await res.json());
  } catch {
    return Response.json({ tables: [] }, { status: 503 });
  }
}
