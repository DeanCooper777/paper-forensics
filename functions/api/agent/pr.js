import { unsealSession } from "../../_lib/session.js";

const UPSTREAM_OWNER = "philmade";
const UPSTREAM_REPO = "paper-forensics";
const UPSTREAM = `${UPSTREAM_OWNER}/${UPSTREAM_REPO}`;

async function gh(path, token, opts = {}) {
  const resp = await fetch(`https://api.github.com${path}`, {
    method: opts.method || "GET",
    headers: {
      Authorization: `Bearer ${token}`,
      "User-Agent": "case.science",
      Accept: "application/vnd.github+json",
      "Content-Type": "application/json",
    },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const text = await resp.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { message: text };
  }
  return { ok: resp.ok, status: resp.status, data };
}

function toBase64Utf8(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

async function resolveAgentAuth(request, env) {
  const auth = request.headers.get("authorization") || "";
  const m = auth.match(/^Bearer\s+cs_tok_(.+)$/i);
  if (m) {
    // Reuse unsealSession by passing a synthetic cookie header
    const payload = await unsealSession(`cs_gh_session=${m[1]}`, env.SESSION_SECRET);
    if (payload && payload.kind === "agent_token" && payload.exp > Date.now() && payload.token) {
      return payload;
    }
    return null;
  }
  // Also allow direct browser session cookie
  return unsealSession(request.headers.get("cookie") || "", env.SESSION_SECRET);
}

// POST /api/agent/pr — commits audits/<slug>/audit.json + recipes/*.py and opens a PR AS the user.
export async function onRequestPost({ request, env }) {
  const user = await resolveAgentAuth(request, env);
  if (!user || !user.token || !user.login) {
    return Response.json({ error: "Invalid or expired agent token. Sign in at https://case.science." }, { status: 401 });
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Invalid JSON body." }, { status: 400 });
  }

  const slug = String(body.slug || "").trim().replace(/[^a-zA-Z0-9._-]/g, "");
  const auditObj = body.audit_json;
  const recipes = body.recipes && typeof body.recipes === "object" ? body.recipes : {};
  if (!slug || !auditObj || typeof auditObj !== "object") {
    return Response.json({ error: "Required fields: slug (string) and audit_json (object)." }, { status: 400 });
  }

  const token = user.token;
  const login = user.login;

  // 1. Get upstream main SHA
  const upRef = await gh(`/repos/${UPSTREAM}/git/ref/heads/main`, token);
  if (!upRef.ok) {
    return Response.json({ error: "Could not read upstream main branch.", detail: upRef.data }, { status: 502 });
  }
  const baseSha = upRef.data.object.sha;

  // 2. Use upstream directly if user is owner, otherwise ensure fork exists
  let targetOwner = UPSTREAM_OWNER;
  if (login.toLowerCase() !== UPSTREAM_OWNER.toLowerCase()) {
    targetOwner = login;
    const forkCheck = await gh(`/repos/${login}/${UPSTREAM_REPO}`, token);
    if (!forkCheck.ok) {
      const forkCreate = await gh(`/repos/${UPSTREAM}/forks`, token, { method: "POST", body: {} });
      if (!forkCreate.ok) {
        return Response.json({ error: "Could not fork repository under your account.", detail: forkCreate.data }, { status: 502 });
      }
      // Brief pause for GitHub fork provisioning
      await new Promise((r) => setTimeout(r, 2500));
    }
  }

  // 3. Create branch audit/<slug>-<ts>
  const branch = `audit/${slug}-${Date.now().toString(36).slice(-4)}`;
  const refRes = await gh(`/repos/${targetOwner}/${UPSTREAM_REPO}/git/refs`, token, {
    method: "POST",
    body: { ref: `refs/heads/${branch}`, sha: baseSha },
  });
  if (!refRes.ok) {
    return Response.json({ error: "Could not create branch.", detail: refRes.data }, { status: 502 });
  }

  // 4. Commit audits/<slug>/audit.json
  const auditContent = JSON.stringify(auditObj, null, 2) + "\n";
  const putAudit = await gh(`/repos/${targetOwner}/${UPSTREAM_REPO}/contents/audits/${slug}/audit.json`, token, {
    method: "PUT",
    body: {
      message: `audit(${slug}): add verified audit via case.science`,
      content: toBase64Utf8(auditContent),
      branch,
    },
  });
  if (!putAudit.ok) {
    return Response.json({ error: "Could not commit audit.json.", detail: putAudit.data }, { status: 502 });
  }

  // 5. Commit recipes/*.py
  for (const [fname, code] of Object.entries(recipes)) {
    const safeName = String(fname).replace(/[^a-zA-Z0-9._-]/g, "");
    if (!safeName.endsWith(".py")) continue;
    const putRec = await gh(
      `/repos/${targetOwner}/${UPSTREAM_REPO}/contents/audits/${slug}/recipes/${safeName}`,
      token,
      {
        method: "PUT",
        body: {
          message: `audit(${slug}): add recipe ${safeName}`,
          content: toBase64Utf8(String(code)),
          branch,
        },
      }
    );
    if (!putRec.ok) {
      return Response.json({ error: `Could not commit recipe ${safeName}.`, detail: putRec.data }, { status: 502 });
    }
  }

  // 6. Open Pull Request on philmade/paper-forensics AS @login
  const prTitle = String(body.pr_title || `Audit ${slug}: ${auditObj.title || slug}`).slice(0, 140);
  const prBody = [
    `Submitted via **case.science** as **@${login}**.`,
    "",
    `- **Target:** \`${auditObj.target || slug}\``,
    `- **Outcome:** \`${auditObj.outcome || "inconclusive"}\``,
    `- **Summary:** ${auditObj.summary || ""}`,
  ].join("\n");

  const headRef = targetOwner === UPSTREAM_OWNER ? branch : `${targetOwner}:${branch}`;
  const prRes = await gh(`/repos/${UPSTREAM}/pulls`, token, {
    method: "POST",
    body: { title: prTitle, head: headRef, base: "main", body: prBody },
  });
  if (!prRes.ok) {
    return Response.json({ error: "Could not open Pull Request.", detail: prRes.data }, { status: 502 });
  }

  return Response.json({
    ok: true,
    author: login,
    pr_number: prRes.data.number,
    pr_url: prRes.data.html_url,
    branch,
  });
}
