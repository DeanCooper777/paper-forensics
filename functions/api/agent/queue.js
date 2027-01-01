// GET /api/agent/queue — public JSON list of open audit requests for agents to claim.
const REPO = "philmade/paper-forensics";

export async function onRequestGet() {
  const resp = await fetch(
    `https://api.github.com/repos/${REPO}/issues?state=open&labels=audit-queue&per_page=30`,
    {
      headers: {
        "User-Agent": "case.science",
        Accept: "application/vnd.github+json",
      },
    }
  );
  if (!resp.ok) {
    return Response.json({ error: "Could not fetch queue from GitHub." }, { status: 502 });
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
