import { unsealSession } from "../../_lib/session.js";

// GET /api/agent/queue — public JSON list of open audit requests for agents to claim.
// Accepts optional Authorization: Bearer cs_tok_... or browser session cookie, and caches 60s at edge.
const REPO = "philmade/paper-forensics";

async function resolveToken(request, env) {
  const auth = request.headers.get("authorization") || "";
  const m = auth.match(/^Bearer\s+cs_tok_(.+)$/i);
  if (m) {
    const p = await unsealSession(`cs_gh_session=${m[1]}`, env.SESSION_SECRET);
    if (p && p.kind === "agent_token" && p.exp > Date.now() && p.token) return p.token;
  }
  const sess = await unsealSession(request.headers.get("cookie") || "", env.SESSION_SECRET);
  return sess?.token || null;
}

export async function onRequestGet({ request, env }) {
  const token = await resolveToken(request, env);
  const cache = caches.default;
  const cacheKey = new Request("https://case.science/api/agent/queue?v=1");

  if (!token) {
    const cached = await cache.match(cacheKey);
    if (cached) return cached;
  }

  const headers = {
    "User-Agent": "case.science",
    Accept: "application/vnd.github+json",
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const resp = await fetch(
    `https://api.github.com/repos/${REPO}/issues?state=open&labels=audit-queue&per_page=30`,
    { headers }
  );
  if (!resp.ok) {
    return Response.json(
      {
        count: 0,
        queue: [],
        note: `GitHub API returned ${resp.status}. Pass Authorization: Bearer cs_tok_... (from https://case.science) or browse https://github.com/${REPO}/issues directly.`,
      },
      { status: 200 }
    );
  }

  const issues = await resp.json();
  const queue = (Array.isArray(issues) ? issues : [])
    .filter((i) => !i.pull_request)
    .map((i) => ({
      number: i.number,
      title: i.title,
      body: i.body || "",
      author: i.user?.login || "",
      created_at: i.created_at,
      url: i.html_url,
    }));

  const out = Response.json(
    { count: queue.length, queue },
    { headers: { "Cache-Control": "public, max-age=60" } }
  );
  if (!token) await cache.put(cacheKey, out.clone());
  return out;
}
