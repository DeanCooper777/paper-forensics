import { unsealSession } from "../_lib/session.js";

const REPO = "philmade/paper-forensics";

export async function onRequestPost({ request, env }) {
  const session = await unsealSession(request.headers.get("cookie") || "", env.SESSION_SECRET);
  if (!session || !session.token) {
    return Response.json({ error: "Sign in with GitHub first." }, { status: 401 });
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Invalid JSON body." }, { status: 400 });
  }

  const text = String(body.content || "").trim();
  const mode = body.mode === "audit" ? "audit" : "queue";
  if (!text || text.length < 4) {
    return Response.json({ error: "Paste a DOI, NCT ID, or audit result first." }, { status: 400 });
  }

  const firstLine = text.split("\n")[0].slice(0, 80);
  const title = mode === "audit" ? `Audit: ${firstLine}` : `Queue: ${firstLine}`;
  const issueBody =
    mode === "audit"
      ? `Submitted via case.science by @${session.login}:\n\n${text}`
      : `Target: \`${text}\`\n\nQueued via case.science by @${session.login}.`;

  const ghResp = await fetch(`https://api.github.com/repos/${REPO}/issues`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${session.token}`,
      "User-Agent": "case.science",
      Accept: "application/vnd.github+json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      title,
      body: issueBody,
      labels: [mode === "audit" ? "community-audit" : "audit-queue"],
    }),
  });

  const data = await ghResp.json();
  if (!ghResp.ok) {
    return Response.json(
      { error: data.message || "GitHub rejected the submission." },
      { status: ghResp.status }
    );
  }

  return Response.json({
    ok: true,
    number: data.number,
    url: data.html_url,
    login: session.login,
  });
}
