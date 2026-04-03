import { NextRequest, NextResponse } from "next/server";

const BACKEND = "http://127.0.0.1:8000";

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  const searchParams = request.nextUrl.searchParams.toString();
  const url = `${BACKEND}/${path.join("/")}${searchParams ? `?${searchParams}` : ""}`;

  try {
    const res = await fetch(url, {
      signal: AbortSignal.timeout(30000),  // 30 second timeout to allow backend to process all symbols
    });

    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : "Unknown error";
    return NextResponse.json({ error: message }, { status: 502 });
  }
}
