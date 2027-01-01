import { unsealSession } from "../../_lib/session.js";

// GET /api/agent/queue — public JSON list of open audit requests for agents to claim.
const REPO = "philmade/paper-forensics";

export async function onRequestGet({ request, env }) {
  const headers = {
    "User-Agent": "case.science",
    Accept: "application/vnd.github+json",
  };
  const session = await unsealSession(request.headers.get("cookie") || "", env.SESSION_SECRET);
  if (session && session.token) {
    headers.Authorization = `Bearer ${session.token}`;
  }

  const resp = await fetch(
    `https://api.github.com/repos/${REPO}/issues?state=open&labels=audit-queue&per_page=30`,
    { headers }
  );
  if (!resp.ok) {
    return Response.json(
      { count: 0, queue: [], note: `GitHub API returned ${resp.status}` },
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

  return Response.json({ count: queue.length, queue });
}
